import {
  ArrowLeft,
  BrainCircuit,
  CheckCircle2,
  Copy,
  FileText,
  MessageSquare,
  Search,
} from "lucide-react";

import {
  useEffect,
  useState,
} from "react";

import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";

import LoadingState from "../components/LoadingState";
import Toast from "../components/Toast";
import CitationText from "../components/CitationText";

import {
  askAssistant,
  extractPaperText,
  formatNumber,
  getPaper,
  getPaperText,
  getPaperPassage,
  normalizePaperResponse,
} from "../lib/api";

export default function Paper() {
  const { paperId } =
    useParams();

  const navigate = useNavigate();

  const [paper, setPaper] =
    useState(null);

  const [text, setText] =
    useState("");

  const [searchParams] =
    useSearchParams();

  const [passage, setPassage] =
    useState(null);

  const [citationNumber, setCitationNumber] =
    useState(null);

  const [loading, setLoading] =
    useState(true);

  const [textLoading, setTextLoading] =
    useState(true);

  const [question, setQuestion] =
    useState("");

  const [asking, setAsking] =
    useState(false);

  const [answer, setAnswer] =
    useState(null);

  const [toast, setToast] =
    useState(null);

  async function loadPaper() {
    try {
      setLoading(true);
      setTextLoading(true);

      const paperResponse =
        await getPaper(paperId);

      const normalized =
        normalizePaperResponse(
          paperResponse
        );

      setPaper(normalized);

      const passageId = searchParams.get("passage");
      const citationId = searchParams.get("citation");
      setCitationNumber(
        citationId ? Number(citationId) : null
      );

      if (passageId !== null && passageId !== "") {
        try {
          setPassage(
            await getPaperPassage(
              paperId,
              passageId
            )
          );
        } catch {
          setPassage(null);
        }
      } else {
        setPassage(null);
      }

      try {
        const textResponse =
          await getPaperText(
            paperId
          );

        setText(
          extractPaperText(
            textResponse
          )
        );
      } catch (textError) {
        setText("");

        setToast({
          type: "warning",
          message:
            `Paper metadata loaded, but text could not be retrieved: ${textError.message}`,
        });
      }
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });
    } finally {
      setLoading(false);
      setTextLoading(false);
    }
  }

  useEffect(() => {
    if (paperId) {
      loadPaper();
    }
  }, [paperId, searchParams]);

  async function askAboutPaper() {
    const value =
      question.trim();

    if (!value) {
      return;
    }

    try {
      setAsking(true);

      const result =
        await askAssistant({
          question: value,
          topK: 5,
          paperId,
        });

      setAnswer(result);
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });
    } finally {
      setAsking(false);
    }
  }

  async function copyText() {
    if (!text) {
      return;
    }

    try {
      await navigator.clipboard.writeText(
        text
      );

      setToast({
        type: "success",
        message:
          "Extracted text copied to clipboard.",
      });
    } catch {
      setToast({
        type: "error",
        message:
          "Could not copy the text.",
      });
    }
  }

  if (loading) {
    return (
      <div className="page-content">
        <LoadingState
          label="Loading research paper..."
        />
      </div>
    );
  }

  if (!paper) {
    return (
      <div className="page-content">
        <div className="error-state">
          <FileText size={28} />

          <h2>
            Research paper not found
          </h2>

          <p>
            The requested paper could not
            be loaded from the backend.
          </p>

          <Link
            to="/library"
            className="primary-button"
          >
            Back to Library
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="page-content paper-page">
      <Toast
        {...(toast || {})}
        onClose={() => setToast(null)}
      />

      <button
        className="back-button"
        onClick={() =>
          navigate("/library")
        }
      >
        <ArrowLeft size={16} />
        Back to Library
      </button>

      <section className="paper-hero">
        <div className="paper-large-icon">
          <FileText size={29} />
        </div>

        <div className="paper-hero-content">
          <div className="eyebrow">
            <CheckCircle2 size={14} />
            Research document
          </div>

          <h1>
            {paper.title}
          </h1>

          <p className="paper-source-name">
            {paper.filename}
          </p>

          <div className="paper-stats">
            <span>
              <FileText size={15} />
              {paper.pages} pages
            </span>

            <span>
              <Search size={15} />
              {formatNumber(
                paper.characters
              )}{" "}
              characters
            </span>

            {paper.chunks > 0 && (
              <span>
                {formatNumber(
                  paper.chunks
                )}{" "}
                indexed chunks
              </span>
            )}
          </div>
        </div>
      </section>

      <section className="paper-question-card">
        <div className="question-card-heading">
          <div className="ai-card-icon small">
            <BrainCircuit size={19} />
          </div>

          <div>
            <span className="section-kicker">
              PAPER INTELLIGENCE
            </span>

            <h2>
              Ask AI about this paper
            </h2>
          </div>
        </div>

        <div className="paper-question-form">
          <textarea
            value={question}
            onChange={(event) =>
              setQuestion(
                event.target.value
              )
            }
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey
              ) {
                event.preventDefault();
                askAboutPaper();
              }
            }}
            placeholder="What is the main objective of this research?"
            rows={3}
          />

          <button
            className="primary-button"
            onClick={askAboutPaper}
            disabled={
              asking ||
              !question.trim()
            }
          >
            {asking ? (
              <>
                <span className="button-spinner" />
                Thinking...
              </>
            ) : (
              <>
                <MessageSquare size={17} />
                Ask Assistant
              </>
            )}
          </button>
        </div>

        {answer && (
          <div className="paper-answer">
            <div className="answer-header">
              <span>
                Research Answer
              </span>

              {answer.grounded && (
                <span className="grounded-badge">
                  <CheckCircle2 size={13} />
                  Grounded
                </span>
              )}
            </div>

            <div className="answer-body">
              {answer.answer ? (
                <CitationText
                  text={answer.answer}
                  sources={answer.sources}
                />
              ) : (
                "No answer returned."
              )}
            </div>

            {Array.isArray(
              answer.sources
            ) &&
              answer.sources.length >
                0 && (
                <div className="answer-sources">
                  <strong>
                    Sources
                  </strong>

                  {answer.sources.map(
                    (source, index) => (
                      <div
                        className="source-item"
                        key={
                          source.chunk_id ??
                          index
                        }
                      >
                        <span>
                          {index + 1}
                        </span>

                        <p>
                          {source.text ||
                            source.content ||
                            source.chunk ||
                            "Retrieved research passage"}
                        </p>
                      </div>
                    )
                  )}
                </div>
              )}
          </div>
        )}
      </section>

      <section className="text-section">
        <div className="section-heading">
          <div>
            <span className="section-kicker">
              DOCUMENT CONTENT
            </span>

            <h2>
              Extracted Text
            </h2>
          </div>

          {text && (
            <button
              className="secondary-button"
              onClick={copyText}
            >
              <Copy size={15} />
              Copy text
            </button>
          )}
        </div>

        {textLoading ? (
          <LoadingState
            label="Retrieving extracted text..."
          />
        ) : text ? (
          <>
            {passage && (
              <article
                className="document-passage"
                id="passage"
              >
                <span className="section-kicker">
                  CITED PASSAGE · SOURCE {citationNumber || "—"}
                </span>
                <p>{passage.text}</p>
              </article>
            )}
            <article className="document-text">
              {text}
            </article>
          </>
        ) : (
          <div className="document-empty">
            <FileText size={27} />

            <h3>
              No extracted text available
            </h3>

            <p>
              The paper metadata exists, but
              the backend did not return
              stored text for this document.
              Check the backend paper-text
              endpoint and database record.
            </p>
          </div>
        )}
      </section>
    </div>
  );
}