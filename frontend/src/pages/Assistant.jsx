import {
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  Clipboard,
  FileText,
  Lock,
  MessageSquare,
  RotateCcw,
  Send,
  SlidersHorizontal,
  Sparkles,
  Trash2,
} from "lucide-react";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  useSearchParams,
} from "react-router-dom";

import Toast from "../components/Toast";
import LoadingState from "../components/LoadingState";
import CitationText from "../components/CitationText";

import {
  askAssistant,
  comparePapers,
  getPapers,
  normalizePapersResponse,
  summarizePapers,
} from "../lib/api";

const SUGGESTIONS = [
  "What is the main objective of this research?",
  "What methodology was used and why?",
  "What are the most important findings?",
  "What limitations do the authors identify?",
];

function AnswerBlock({
  item,
  onCopy,
}) {
  const answer =
    item.answer;

  return (
    <article className="assistant-answer-block">
      <div className="answer-card-header">
        <div className="answer-title">
          <div className="ai-card-icon small">
            <BrainCircuit size={18} />
          </div>

          <div>
            <span className="section-kicker">
              RESEARCH ANSWER
            </span>

            <h2>
              Grounded response
            </h2>
          </div>
        </div>

        <div className="answer-badges">
          {answer?.grounded ? (
            <span className="grounded-badge">
              <CheckCircle2
                size={13}
              />
              Grounded
            </span>
          ) : (
            <span className="warning-badge">
              Retrieval insufficient
            </span>
          )}

          {answer?.model && (
            <span className="model-badge">
              {answer.model}
            </span>
          )}

          <button
            className="icon-button"
            onClick={() =>
              onCopy(
                answer?.answer ||
                  ""
              )
            }
            title="Copy answer"
          >
            <Clipboard size={15} />
          </button>
        </div>
      </div>

      <div className="answer-content">
        {answer?.answer ? (
          <CitationText
            text={answer.answer}
            sources={answer.sources}
          />
        ) : (
          "No answer was returned."
        )}
      </div>

      <div className="answer-footer">
        <span>
          {answer?.source_count ??
            answer?.sources
              ?.length ??
            0}{" "}
          research sources retrieved
        </span>

        <span>
          {item.question}
        </span>
      </div>

    </article>
  );
}

export default function Assistant() {
  const [
    searchParams,
    setSearchParams,
  ] = useSearchParams();

  const initialPaper =
    searchParams.get(
      "paper"
    ) || "";

  const [papers, setPapers] =
    useState([]);

  const [paperId, setPaperId] =
    useState(initialPaper);

  const [question, setQuestion] =
    useState("");

  const [history, setHistory] =
    useState(() => {
      try {
        return JSON.parse(
          localStorage.getItem(
            "researchai.assistant.history"
          ) || "[]"
        );
      } catch {
        return [];
      }
    });

  const [comparison, setComparison] =
    useState(null);

  const [comparing, setComparing] =
    useState(false);

  const [
    loadingPapers,
    setLoadingPapers,
  ] = useState(true);

  const [asking, setAsking] =
    useState(false);

  const [topK, setTopK] =
    useState(24);

  const [
    minScore,
    setMinScore,
  ] = useState(0.08);

  const [
    advanced,
    setAdvanced,
  ] = useState(false);

  const [toast, setToast] =
    useState(null);

  const [summary, setSummary] =
    useState(null);

  const [summarizing, setSummarizing] =
    useState(false);

  useEffect(() => {
    try {
      localStorage.setItem(
        "researchai.assistant.history",
        JSON.stringify(history)
      );
    } catch {
      // ignore storage issues
    }
  }, [history]);

  useEffect(() => {
    async function loadPapers() {
      try {
        const response =
          await getPapers();

        setPapers(
          normalizePapersResponse(
            response
          )
        );
      } catch (error) {
        setToast({
          type: "error",
          message:
            error.message,
        });
      } finally {
        setLoadingPapers(false);
      }
    }

    loadPapers();
  }, []);

  useEffect(() => {
    setSearchParams(
      (current) => {
        const next =
          new URLSearchParams(
            current
          );

        if (paperId) {
          next.set(
            "paper",
            paperId
          );
        } else {
          next.delete("paper");
        }

        return next;
      },
      {
        replace: true,
      }
    );
  }, [
    paperId,
    setSearchParams,
  ]);

  const selectedPaper =
    useMemo(
      () =>
        papers.find(
          (paper) =>
            paper.id ===
            paperId
        ),
      [papers, paperId]
    );

  async function submitQuestion(
    value = question
  ) {
    const clean =
      value.trim();

    if (
      !clean ||
      asking
    ) {
      return;
    }

    setQuestion("");
    setAsking(true);

    try {
      const answer =
        await askAssistant({
          question: clean,
          topK,
          paperId:
            paperId || null,
          minScore,
        });

      setHistory(
        (current) => [
          ...current,
          {
            question:
              clean,

            answer,

            createdAt:
              Date.now(),
          },
        ]
      );
    } catch (error) {
      setToast({
        type: "error",
        message:
          error.message,
      });

      setQuestion(clean);
    } finally {
      setAsking(false);
    }
  }

  async function copyAnswer(
    value
  ) {
    try {
      await navigator.clipboard.writeText(
        value
      );

      setToast({
        type: "success",
        message:
          "Answer copied to clipboard.",
      });
    } catch {
      setToast({
        type: "error",
        message:
          "Could not copy the answer.",
      });
    }
  }

  async function generateSummary() {
    try {
      setSummarizing(true);
      const selectedIds = paperId
        ? [paperId]
        : papers.map((paper) => paper.id);

      const result = await summarizePapers({
        paperIds: selectedIds,
      });

      setSummary(result);
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });
    } finally {
      setSummarizing(false);
    }
  }

  async function generateComparison() {
    if (!papers.length) {
      return;
    }

    try {
      setComparing(true);
      const selectedIds = paperId
        ? [paperId]
        : papers.slice(0, 3).map((paper) => paper.id);

      const result = await comparePapers({
        paperIds: selectedIds,
      });

      setComparison(result);
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });
    } finally {
      setComparing(false);
    }
  }

  function handleKeyDown(
    event
  ) {
    if (
      event.key ===
        "Enter" &&
      !event.shiftKey
    ) {
      event.preventDefault();

      submitQuestion();
    }
  }

  return (
    <div className="page-content assistant-page">
      <Toast
        {...(toast || {})}
        onClose={() =>
          setToast(null)
        }
      />

      <section className="assistant-header assistant-header-premium">
        <div className="assistant-title-icon">
          <BrainCircuit size={26} />
        </div>

        <div>
          <div className="eyebrow">
            <Sparkles size={14} />
            Research intelligence
          </div>

          <h1>
            AI Research Assistant
          </h1>

          <p>
            Interrogate your indexed
            literature with grounded,
            evidence-aware answers.
          </p>
        </div>

        <div className="assistant-header-badge">
          <span className="status-dot" />
          RAG ONLINE
        </div>
      </section>

      <section className="research-scope-card glass-card">
        <div className="scope-heading">
          <div>
            <span className="section-kicker">
              RESEARCH SCOPE
            </span>

            <h2>
              Choose your knowledge
              boundary
            </h2>

            <p>
              Control exactly which
              part of your research
              library can support the
              answer.
            </p>
          </div>

          <Lock size={19} />
        </div>

        {loadingPapers ? (
          <LoadingState
            label="Loading research library..."
          />
        ) : (
          <>
            <div className="scope-select-wrap">
              <FileText size={17} />

              <select
                value={paperId}
                onChange={(event) =>
                  setPaperId(
                    event.target
                      .value
                  )
                }
              >
                <option value="">
                  All indexed research
                  papers
                </option>

                {papers.map(
                  (paper) => (
                    <option
                      key={paper.id}
                      value={
                        paper.id
                      }
                    >
                      {paper.title}
                    </option>
                  )
                )}
              </select>

              <ChevronDown size={16} />
            </div>

            <div className="scope-status">
              {paperId ? (
                <>
                  <Lock size={14} />

                  Paper-specific mode:

                  <strong>
                    {selectedPaper?.title ||
                      "selected paper"}
                  </strong>
                </>
              ) : (
                <>
                  <CheckCircle2
                    size={14}
                  />

                  Library mode: retrieval
                  can use all indexed
                  research papers.
                </>
              )}
            </div>
          </>
        )}
      </section>

      <section className="question-card question-card-premium">
        <div className="question-heading">
          <MessageSquare size={18} />

          <div>
            <span className="section-kicker">
              RESEARCH QUESTION
            </span>

            <h2>
              What would you like to
              know?
            </h2>
          </div>

          <button
            className={`advanced-toggle ${
              advanced
                ? "active"
                : ""
            }`}
            onClick={() =>
              setAdvanced(
                (value) =>
                  !value
              )
            }
          >
            <SlidersHorizontal
              size={15}
            />
            Retrieval controls
          </button>
        </div>

        <textarea
          value={question}
          onChange={(event) =>
            setQuestion(
              event.target
                .value
            )
          }
          onKeyDown={
            handleKeyDown
          }
          placeholder="Ask about objectives, methods, findings, limitations, comparisons, or evidence..."
          rows={5}
          disabled={asking}
        />

        {advanced && (
          <div className="retrieval-controls">
            <label>
              <span>
                Top passages
                <strong>
                  {topK}
                </strong>
              </span>

              <input
                type="range"
                min="1"
                max="50"
                value={topK}
                onChange={(
                  event
                ) =>
                  setTopK(
                    Number(
                      event.target
                        .value
                    )
                  )
                }
              />
            </label>

            <label>
              <span>
                Minimum relevance
                <strong>
                  {Math.round(
                    minScore * 100
                  )}
                  %
                </strong>
              </span>

              <input
                type="range"
                min="0"
                max="0.8"
                step="0.05"
                value={minScore}
                onChange={(
                  event
                ) =>
                  setMinScore(
                    Number(
                      event.target
                        .value
                    )
                  )
                }
              />
            </label>
          </div>
        )}

        <div className="question-footer">
          <span>
            Enter to ask · Shift +
            Enter for a new line
          </span>

          <div className="assistant-action-group">
            <button
              className="secondary-button compact-button"
              onClick={generateSummary}
              disabled={summarizing || papers.length === 0}
            >
              {summarizing ? (
                <>
                  <span className="button-spinner" />
                  Summarizing...
                </>
              ) : (
                <>
                  <Sparkles size={15} />
                  Summarize research
                </>
              )}
            </button>

            <button
              className="primary-button"
              onClick={() =>
                submitQuestion()
              }
              disabled={
                asking ||
                !question.trim()
              }
            >
              {asking ? (
                <>
                  <span className="button-spinner" />
                  Retrieving research...
                </>
              ) : (
                <>
                  <Send size={16} />
                  Ask Assistant
                </>
              )}
            </button>
          </div>
        </div>

        {summary && (
          <div className="summary-card glass-card">
            <div className="scope-heading">
              <div>
                <span className="section-kicker">OVERVIEW</span>
                <h2>Research summary</h2>
              </div>
              <button
                className="icon-button"
                onClick={() => copyAnswer(summary.summary || "")}
                title="Copy summary"
              >
                <Clipboard size={15} />
              </button>
            </div>
            <div className="answer-content">{summary.summary}</div>
            <div className="answer-footer">
              <span>{summary.paper_count} papers included</span>
              <span>{summary.model || "Grounded summary"}</span>
            </div>
          </div>
        )}

        {history.length ===
          0 && (
          <div className="assistant-suggestions">
            <span>
              Try a focused question
            </span>

            {SUGGESTIONS.map(
              (suggestion) => (
                <button
                  key={suggestion}
                  onClick={() =>
                    setQuestion(
                      suggestion
                    )
                  }
                >
                  {suggestion}
                </button>
              )
            )}
          </div>
        )}
      </section>

      {asking && (
        <LoadingState
          label="Searching research passages and generating a grounded answer..."
        />
      )}

      {history.length >
        0 && (
        <section className="assistant-history">
          <div className="history-heading">
            <div>
              <span className="section-kicker">
                SESSION
              </span>

              <h2>
                Research conversation
              </h2>
            </div>

            <div className="history-actions">
              <span>
                {history.length}{" "}
                {history.length ===
                1
                  ? "question"
                  : "questions"}
              </span>

              <button
                className="secondary-button compact-button"
                onClick={() =>
                  setHistory([])
                }
              >
                <Trash2
                  size={14}
                />
                Clear
              </button>
            </div>
          </div>

          {history.map(
            (
              item,
              index
            ) => (
              <div
                className="conversation-turn"
                key={
                  item.createdAt
                }
              >
                <div className="user-question">
                  <span>
                    {String(
                      index + 1
                    ).padStart(
                      2,
                      "0"
                    )}
                  </span>

                  <p>
                    {
                      item.question
                    }
                  </p>
                </div>

                <AnswerBlock
                  item={item}
                  onCopy={
                    copyAnswer
                  }
                />
              </div>
            )
          )}

          <button
            className="secondary-button continue-research"
            onClick={() =>
              document
                .querySelector(
                  ".question-card textarea"
                )
                ?.focus()
            }
          >
            <RotateCcw
              size={15}
            />
            Continue research
          </button>
        </section>
      )}
    </div>
  );
}