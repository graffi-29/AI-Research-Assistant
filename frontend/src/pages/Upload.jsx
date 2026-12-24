import {
  CheckCircle2,
  CloudUpload,
  FileText,
  ShieldCheck,
  X,
} from "lucide-react";

import {
  useRef,
  useState,
} from "react";

import {
  useNavigate,
} from "react-router-dom";

import Toast from "../components/Toast";

import {
  uploadPaper,
} from "../lib/api";

export default function Upload() {
  const navigate = useNavigate();

  const inputRef = useRef(null);

  const [file, setFile] =
    useState(null);

  const [dragging, setDragging] =
    useState(false);

  const [uploading, setUploading] =
    useState(false);

  const [progress, setProgress] =
    useState(0);

  const [toast, setToast] =
    useState(null);

  function selectFile(selected) {
    if (!selected) {
      return;
    }

    if (
      !selected.name
        .toLowerCase()
        .endsWith(".pdf")
    ) {
      setToast({
        type: "error",
        message:
          "Only PDF research papers are supported.",
      });

      return;
    }

    setFile(selected);
    setToast(null);
  }

  function handleDrop(event) {
    event.preventDefault();

    setDragging(false);

    const dropped =
      event.dataTransfer.files?.[0];

    selectFile(dropped);
  }

  async function handleUpload() {
    if (!file) {
      setToast({
        type: "warning",
        message:
          "Choose a PDF before uploading.",
      });

      return;
    }

    try {
      setUploading(true);
      setProgress(10);

      const result =
        await uploadPaper(
          file,
          setProgress
        );

      setProgress(100);

      const paperId =
        result?.paper?.id ||
        result?.id;

      setToast({
        type: "success",
        message:
          "Research paper uploaded and processed successfully.",
      });

      setTimeout(() => {
        if (paperId) {
          navigate(
            `/paper/${paperId}`
          );
        } else {
          navigate("/library");
        }
      }, 700);
    } catch (error) {
      setToast({
        type: "error",
        message: error.message,
      });

      setProgress(0);
    } finally {
      setUploading(false);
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
            <CloudUpload size={15} />
            Research ingestion
          </div>

          <h1>
            Upload a research paper
          </h1>

          <p>
            Import a PDF and ResearchAI will
            extract, chunk, embed and index
            its contents for semantic retrieval.
          </p>
        </div>
      </section>

      <div className="upload-layout">
        <div className="upload-main">
          <div
            className={`drop-zone ${
              dragging
                ? "drop-zone-active"
                : ""
            } ${
              file
                ? "drop-zone-selected"
                : ""
            }`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() =>
              setDragging(false)
            }
            onDrop={handleDrop}
            onClick={() =>
              !uploading &&
              inputRef.current?.click()
            }
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,application/pdf"
              hidden
              onChange={(event) =>
                selectFile(
                  event.target.files?.[0]
                )
              }
            />

            {file ? (
              <>
                <div className="upload-file-icon">
                  <FileText size={28} />
                </div>

                <h2>
                  {file.name}
                </h2>

                <p>
                  {(
                    file.size /
                    (1024 * 1024)
                  ).toFixed(2)}{" "}
                  MB · PDF document
                </p>

                {!uploading && (
                  <button
                    className="upload-remove"
                    onClick={(event) => {
                      event.stopPropagation();
                      setFile(null);
                    }}
                  >
                    <X size={15} />
                    Remove
                  </button>
                )}
              </>
            ) : (
              <>
                <div className="upload-icon">
                  <CloudUpload size={30} />
                </div>

                <h2>
                  Drop your PDF here
                </h2>

                <p>
                  or click to browse your
                  computer
                </p>

                <span className="upload-format">
                  PDF files only
                </span>
              </>
            )}
          </div>

          {uploading && (
            <div className="upload-progress">
              <div className="progress-header">
                <span>
                  Processing research paper
                </span>

                <strong>
                  {progress}%
                </strong>
              </div>

              <div className="progress-track">
                <div
                  className="progress-value"
                  style={{
                    width: `${progress}%`,
                  }}
                />
              </div>

              <span className="progress-note">
                Extracting text and preparing
                the research for semantic search...
              </span>
            </div>
          )}

          <button
            className="primary-button upload-button"
            onClick={handleUpload}
            disabled={
              !file || uploading
            }
          >
            {uploading ? (
              <>
                <span className="button-spinner" />
                Processing...
              </>
            ) : (
              <>
                <CloudUpload size={18} />
                Upload & Index Paper
              </>
            )}
          </button>
        </div>

        <aside className="upload-info-card">
          <div className="info-card-icon">
            <ShieldCheck size={21} />
          </div>

          <h3>
            Research ingestion pipeline
          </h3>

          <p>
            Every uploaded paper passes
            through the RAG pipeline before
            it becomes searchable.
          </p>

          <div className="pipeline">
            <div>
              <span>01</span>
              <strong>PDF extraction</strong>
              <small>
                Extract document text
              </small>
            </div>

            <div>
              <span>02</span>
              <strong>Chunking</strong>
              <small>
                Split into retrieval passages
              </small>
            </div>

            <div>
              <span>03</span>
              <strong>Embeddings</strong>
              <small>
                Convert text into vectors
              </small>
            </div>

            <div>
              <span>04</span>
              <strong>Vector index</strong>
              <small>
                Enable semantic retrieval
              </small>
            </div>
          </div>

          <div className="security-note">
            <CheckCircle2 size={16} />
            Your papers stay in your local
            research workspace.
          </div>
        </aside>
      </div>
    </div>
  );
}