import {
  ArrowUpRight,
  FileSearch,
  Search as SearchIcon,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";

import {
  useEffect,
  useState,
} from "react";

import {
  Link,
  useSearchParams,
} from "react-router-dom";

import SearchBar from "../components/SearchBar";
import LoadingState from "../components/LoadingState";
import EmptyState from "../components/EmptyState";
import Toast from "../components/Toast";

import {
  scorePercent,
  semanticSearch,
} from "../lib/api";

export default function Search() {
  const [
    searchParams,
    setSearchParams,
  ] = useSearchParams();

  const initialQuery =
    searchParams.get("q") ||
    "";

  const [query, setQuery] =
    useState(initialQuery);

  const [results, setResults] =
    useState([]);

  const [loading, setLoading] =
    useState(false);

  const [searched, setSearched] =
    useState(
      Boolean(initialQuery)
    );

  const [topK, setTopK] =
    useState(8);

  const [
    minScore,
    setMinScore,
  ] = useState(0.3);

  const [
    advanced,
    setAdvanced,
  ] = useState(false);

  const [toast, setToast] =
    useState(null);

  const [
    recentQueries,
    setRecentQueries,
  ] = useState(() => {
    try {
      return JSON.parse(
        localStorage.getItem(
          "researchai.searches"
        ) || "[]"
      );
    } catch {
      return [];
    }
  });

  async function performSearch(
    searchValue = query
  ) {
    const value =
      searchValue.trim();

    if (!value || loading) {
      return;
    }

    setQuery(value);
    setLoading(true);
    setSearched(true);

    setSearchParams({
      q: value,
    });

    try {
      const response =
        await semanticSearch({
          query: value,
          topK,
          minScore,
        });

      setResults(
        Array.isArray(
          response?.results
        )
          ? response.results
          : []
      );

      const next = [
        value,
        ...recentQueries.filter(
          (item) =>
            item.toLowerCase() !==
            value.toLowerCase()
        ),
      ].slice(0, 6);

      setRecentQueries(next);

      localStorage.setItem(
        "researchai.searches",
        JSON.stringify(next)
      );
    } catch (error) {
      setResults([]);

      setToast({
        type: "error",
        message:
          error.message,
      });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (initialQuery) {
      performSearch(
        initialQuery
      );
    }
  }, []);

  return (
    <div className="page-content search-page">
      <Toast
        {...(toast || {})}
        onClose={() =>
          setToast(null)
        }
      />

      <section className="page-header centered search-header-premium">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} />
            Semantic retrieval
          </div>

          <h1>
            Search your research
          </h1>

          <p>
            Discover relevant evidence
            by meaning, not just exact
            keywords.
          </p>
        </div>
      </section>

      <div className="search-toolbar">
        <SearchBar
          value={query}
          onChange={setQuery}
          onSubmit={() =>
            performSearch()
          }
          loading={loading}
          placeholder="Ask a question about your research..."
        />

        <button
          className={`advanced-toggle search-control-toggle ${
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
          Controls
        </button>
      </div>

      {advanced && (
        <div className="search-controls">
          <label>
            <span>
              Results
              <strong>
                {topK}
              </strong>
            </span>

            <input
              type="range"
              min="1"
              max="20"
              value={topK}
              onChange={(event) =>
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
              onChange={(event) =>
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

      {recentQueries.length >
        0 &&
        !loading && (
          <div className="recent-query-row">
            <span>
              Recent
            </span>

            {recentQueries.map(
              (item) => (
                <button
                  key={item}
                  onClick={() =>
                    performSearch(
                      item
                    )
                  }
                >
                  {item}
                </button>
              )
            )}
          </div>
        )}

      {loading ? (
        <LoadingState
          label="Searching semantic research index..."
        />
      ) : searched ? (
        <section className="search-results">
          <div className="results-heading">
            <div>
              <span className="section-kicker">
                SEARCH RESULTS
              </span>

              <h2>
                {results.length}{" "}
                relevant passages
              </h2>
            </div>

            <span className="results-query">
              “{query}”
            </span>
          </div>

          {results.length ===
          0 ? (
            <EmptyState
              icon={FileSearch}
              title="No relevant research passages"
              description="Try a broader question, lower the relevance threshold, or rebuild the search index."
            />
          ) : (
            <div className="results-list">
              {results.map(
                (
                  result,
                  index
                ) => (
                  <article
                    className="result-card result-card-premium"
                    key={`${result.paper_id || "paper"}-${result.chunk_id || index}`}
                  >
                    <div className="result-number">
                      {String(
                        index + 1
                      ).padStart(
                        2,
                        "0"
                      )}
                    </div>

                    <div className="result-body">
                      <div className="result-title-row">
                        <div>
                          <span className="result-paper-label">
                            {result.title ||
                              "Research paper"}
                          </span>

                          <h3>
                            Retrieved
                            research
                            passage
                          </h3>
                        </div>

                        <div className="relevance-score">
                          <span>
                            Relevance
                          </span>

                          <strong>
                            {scorePercent(
                              result.score
                            )}
                          </strong>
                        </div>
                      </div>

                      <p>
                        {result.text ||
                          result.content ||
                          "No passage text returned."}
                      </p>

                      <div className="result-footer">
                        <span>
                          Chunk #
                          {result.chunk_id ??
                            index}
                        </span>

                        {result.paper_id && (
                          <Link
                            to={`/paper/${result.paper_id}`}
                            className="result-link"
                          >
                            Open paper
                            <ArrowUpRight
                              size={
                                14
                              }
                            />
                          </Link>
                        )}
                      </div>
                    </div>
                  </article>
                )
              )}
            </div>
          )}
        </section>
      ) : (
        <div className="search-empty-hero search-empty-premium">
          <div className="search-empty-icon">
            <SearchIcon size={28} />
          </div>

          <h2>
            Ask your research
            library
          </h2>

          <p>
            Start with an
            evidence-oriented
            question.
          </p>

          <div className="example-queries">
            {[
              "What is the main objective of the research?",
              "What are the main findings?",
              "What methodology was used?",
              "What limitations are discussed?",
            ].map(
              (item) => (
                <button
                  key={item}
                  onClick={() =>
                    performSearch(
                      item
                    )
                  }
                >
                  {item}
                </button>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}