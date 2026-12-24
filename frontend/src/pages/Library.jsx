import {
  BookOpen,
  FileSearch,
  RefreshCw,
  Search,
} from "lucide-react";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import PaperCard from "../components/PaperCard";
import LoadingState from "../components/LoadingState";
import EmptyState from "../components/EmptyState";
import Toast from "../components/Toast";
import Modal from "../components/Modal";

import {
  deletePaper,
  getPapers,
  normalizePapersResponse,
} from "../lib/api";

export default function Library() {
  const [papers, setPapers] =
    useState([]);

  const [loading, setLoading] =
    useState(true);

  const [query, setQuery] =
    useState("");

  const [toast, setToast] =
    useState(null);

  const [deleteTarget, setDeleteTarget] =
    useState(null);

  const [deleting, setDeleting] =
    useState(false);

  async function loadPapers() {
    try {
      setLoading(true);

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
        message: error.message,
      });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPapers();
  }, []);

  const filteredPapers = useMemo(() => {
    const value =
      query.trim().toLowerCase();

    if (!value) {
      return papers;
    }

    return papers.filter((paper) =>
      [
        paper.title,
        paper.filename,
        paper.text_preview,
      ]
        .join(" ")
        .toLowerCase()
        .includes(value)
    );
  }, [papers, query]);

  async function confirmDelete() {
    if (!deleteTarget?.id) {
      return;
    }

    try {
      setDeleting(true);

      await deletePaper(
        deleteTarget.id
      );

      setPapers((current) =>
        current.filter(
          (paper) =>
            paper.id !==
            deleteTarget.id
        )
      );

      setDeleteTarget(null);

      setToast({
        type: "success",
        message:
          "Paper deleted successfully.",
      });
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="page-content">
      <Toast
        {...(toast || {})}
        onClose={() => setToast(null)}
      />

      <section className="page-header">
        <div>
          <div className="eyebrow">
            <BookOpen size={15} />
            Knowledge base
          </div>

          <h1>
            Research Library
          </h1>

          <p>
            Browse and manage every research
            paper in your knowledge base.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={loadPapers}
          disabled={loading}
        >
          <RefreshCw
            size={16}
            className={
              loading
                ? "spin"
                : ""
            }
          />
          Refresh
        </button>
      </section>

      <div className="library-toolbar">
        <div className="library-search">
          <Search size={17} />

          <input
            value={query}
            onChange={(event) =>
              setQuery(
                event.target.value
              )
            }
            placeholder="Filter papers..."
          />
        </div>

        <div className="library-count">
          {filteredPapers.length}{" "}
          {filteredPapers.length === 1
            ? "paper"
            : "papers"}
        </div>
      </div>

      {loading ? (
        <LoadingState
          label="Loading research library..."
        />
      ) : filteredPapers.length ===
        0 ? (
        <EmptyState
          icon={
            query
              ? FileSearch
              : BookOpen
          }
          title={
            query
              ? "No papers found"
              : "No research papers yet"
          }
          description={
            query
              ? "Try another search term."
              : "Upload a PDF to start building your research library."
          }
        />
      ) : (
        <div className="library-grid">
          {filteredPapers.map(
            (paper) => (
              <PaperCard
                key={paper.id}
                paper={paper}
                onDelete={() =>
                  setDeleteTarget(
                    paper
                  )
                }
              />
            )
          )}
        </div>
      )}

      <Modal
        open={Boolean(deleteTarget)}
        title="Delete this paper?"
        description={`"${deleteTarget?.title || "This paper"}" will be removed from your library.`}
        confirmText="Delete paper"
        onConfirm={confirmDelete}
        onCancel={() =>
          setDeleteTarget(null)
        }
        loading={deleting}
      />
    </div>
  );
}