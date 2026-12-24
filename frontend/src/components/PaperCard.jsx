import {
  ArrowUpRight,
  FileText,
  Trash2,
} from "lucide-react";

import {
  useNavigate,
} from "react-router-dom";

import {
  formatDate,
  formatNumber,
  truncate,
} from "../lib/api";

export default function PaperCard({
  paper,
  onDelete,
  deleting = false,
}) {
  const navigate = useNavigate();

  if (!paper) {
    return null;
  }

  return (
    <article className="paper-card">
      <div className="paper-card-icon">
        <FileText size={22} />
      </div>

      <div className="paper-card-content">
        <div className="paper-card-heading">
          <button
            className="paper-title"
            onClick={() =>
              navigate(`/paper/${paper.id}`)
            }
          >
            {paper.title}
          </button>

          <button
            className="paper-open-button"
            onClick={() =>
              navigate(`/paper/${paper.id}`)
            }
            title="Open paper"
          >
            <ArrowUpRight size={17} />
          </button>
        </div>

        <div className="paper-filename">
          {paper.filename}
        </div>

        {paper.text_preview && (
          <p className="paper-preview">
            {truncate(
              paper.text_preview,
              190
            )}
          </p>
        )}

        <div className="paper-meta">
          <span>
            {paper.pages || 0} pages
          </span>

          <span className="meta-dot" />

          <span>
            {formatNumber(
              paper.characters
            )}{" "}
            characters
          </span>

          {paper.chunks > 0 && (
            <>
              <span className="meta-dot" />

              <span>
                {formatNumber(
                  paper.chunks
                )} chunks
              </span>
            </>
          )}

          <span className="meta-spacer" />

          <span>
            {formatDate(
              paper.uploaded_at ||
                paper.created_at
            )}
          </span>

          {onDelete && (
            <button
              className="paper-delete-button"
              disabled={deleting}
              onClick={(event) => {
                event.stopPropagation();
                onDelete(paper);
              }}
              title="Delete paper"
            >
              <Trash2 size={15} />
            </button>
          )}
        </div>
      </div>
    </article>
  );
}