import {
  Activity,
  BrainCircuit,
  Database,
  FileText,
  Layers3,
  Plus,
  Search,
  Sparkles,
} from "lucide-react";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  Link,
  useNavigate,
} from "react-router-dom";

import StatCard from "../components/StatCard";
import PaperCard from "../components/PaperCard";
import LoadingState from "../components/LoadingState";
import EmptyState from "../components/EmptyState";
import Toast from "../components/Toast";
import Modal from "../components/Modal";

import {
  deletePaper,
  formatNumber,
  getPapers,
  getSearchStatus,
  normalizePapersResponse,
} from "../lib/api";

export default function Dashboard() {
  const navigate = useNavigate();

  const [papers, setPapers] =
    useState([]);

  const [status, setStatus] =
    useState(null);

  const [loading, setLoading] =
    useState(true);

  const [toast, setToast] =
    useState(null);

  const [deleteTarget, setDeleteTarget] =
    useState(null);

  const [deleting, setDeleting] =
    useState(false);

  async function loadDashboard() {
    try {
      setLoading(true);

      const [papersResponse, statusResponse] =
        await Promise.all([
          getPapers(),
          getSearchStatus(),
        ]);

      setPapers(
        normalizePapersResponse(
          papersResponse
        )
      );

      setStatus(statusResponse);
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
    loadDashboard();
  }, []);

  const recentPapers = useMemo(() => {
    return [...papers]
      .sort((a, b) => {
        const first = new Date(
          a.uploaded_at ||
            a.created_at ||
            0
        ).getTime();

        const second = new Date(
          b.uploaded_at ||
            b.created_at ||
            0
        ).getTime();

        return second - first;
      })
      .slice(0, 5);
  }, [papers]);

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

      setToast({
        type: "success",
        message:
          "Research paper deleted successfully.",
      });

      setDeleteTarget(null);

      const freshStatus =
        await getSearchStatus();

      setStatus(freshStatus);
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

      <section className="hero-section">
        <div>
          <div className="eyebrow">
            <span className="status-dot" />
            Research workspace
          </div>

          <h1>
            Turn papers into
            <span className="gradient-text">
              {" "}insights.
            </span>
          </h1>

          <p>
            Search, understand and interrogate
            your research collection with
            semantic retrieval and AI.
          </p>
        </div>

        <div className="hero-actions">
          <Link
            to="/upload"
            className="primary-button"
          >
            <Plus size={18} />
            Upload Paper
          </Link>

          <Link
            to="/assistant"
            className="secondary-button"
          >
            <Sparkles size={17} />
            Ask AI
          </Link>
        </div>
      </section>

      {loading ? (
        <LoadingState
          label="Loading your research workspace..."
        />
      ) : (
        <>
          <section className="stats-grid">
            <StatCard
              icon={FileText}
              label="Research Papers"
              value={formatNumber(
                papers.length
              )}
              description="Documents in your library"
              accent="blue"
            />

            <StatCard
              icon={Layers3}
              label="Indexed Chunks"
              value={formatNumber(
                status?.total_chunks || 0
              )}
              description="Semantic retrieval units"
              accent="violet"
            />

            <StatCard
              icon={Database}
              label="Indexed Papers"
              value={formatNumber(
                status?.indexed_papers || 0
              )}
              description="Ready for RAG retrieval"
              accent="cyan"
            />

            <StatCard
              icon={Activity}
              label="Index Health"
              value={
                status &&
                (
                  status.healthy ===
                  false
                    ? "Needs attention"
                    : "Operational"
                )
              }
              description="Vector search engine"
              accent="green"
            />
          </section>

          <section className="dashboard-grid">
            <div className="dashboard-main-card">
              <div className="section-heading">
                <div>
                  <span className="section-kicker">
                    COLLECTION
                  </span>

                  <h2>
                    Recent research
                  </h2>
                </div>

                <Link
                  to="/library"
                  className="text-button"
                >
                  View library ?
                </Link>
              </div>

              {recentPapers.length ===
              0 ? (
                <EmptyState
                  title="Your research library is empty"
                  description="Upload your first research paper to start building your AI-powered knowledge base."
                  action={
                    <Link
                      to="/upload"
                      className="primary-button"
                    >
                      <Plus size={17} />
                      Upload first paper
                    </Link>
                  }
                />
              ) : (
                <div className="paper-list">
                  {recentPapers.map(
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
            </div>

            <div className="dashboard-side-card">
              <div className="ai-card-glow" />

              <div className="ai-card-icon">
                <BrainCircuit size={24} />
              </div>

              <span className="section-kicker">
                RESEARCH INTELLIGENCE
              </span>

              <h2>
                Ask questions,
                <br />
                not keywords.
              </h2>

              <p>
                Your assistant retrieves the
                most relevant passages from
                your indexed papers before
                generating an answer.
              </p>

              <button
                className="primary-button full-width"
                onClick={() =>
                  navigate("/assistant")
                }
              >
                <Sparkles size={17} />
                Open AI Assistant
              </button>

              <div className="ai-card-mini-grid">
                <span>Semantic retrieval</span>
                <span>Grounded answers</span>
              </div>

              <div className="ai-card-feature">
                <Search size={15} />
                Semantic retrieval
              </div>

              <div className="ai-card-feature">
                <Database size={15} />
                Research-grounded answers
              </div>
            </div>
          </section>
        </>
      )}

      <Modal
        open={Boolean(deleteTarget)}
        title="Delete research paper?"
        description={`This will remove "${deleteTarget?.title || "this paper"}" from your library. Its indexed research chunks will also need to be removed from the search index.`}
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