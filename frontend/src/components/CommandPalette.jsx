import {
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import {
  ArrowRight,
  Command,
  FileUp,
  Library,
  MessageSquare,
  Search,
  Sparkles,
  X,
} from "lucide-react";

import { useNavigate } from "react-router-dom";

const ACTIONS = [
  {
    id: "assistant",
    label: "Ask AI Assistant",
    hint: "Open research intelligence",
    icon: MessageSquare,
    to: "/assistant",
    keywords:
      "ai ask question chat assistant research",
  },

  {
    id: "search",
    label: "Semantic Search",
    hint: "Search your research by meaning",
    icon: Search,
    to: "/search",
    keywords:
      "search semantic find retrieval",
  },

  {
    id: "upload",
    label: "Upload Research Paper",
    hint: "Add a PDF to your knowledge base",
    icon: FileUp,
    to: "/upload",
    keywords:
      "upload pdf import paper document",
  },

  {
    id: "library",
    label: "Open Research Library",
    hint: "Browse indexed papers",
    icon: Library,
    to: "/library",
    keywords:
      "library papers documents collection",
  },

  {
    id: "dashboard",
    label: "Open Dashboard",
    hint: "See workspace overview",
    icon: Sparkles,
    to: "/dashboard",
    keywords:
      "home overview stats dashboard",
  },
];

export default function CommandPalette({
  open,
  onClose,
}) {
  const navigate = useNavigate();

  const [query, setQuery] =
    useState("");

  const [active, setActive] =
    useState(0);

  const inputRef = useRef(null);

  const results = useMemo(() => {
    const value =
      query.trim().toLowerCase();

    if (!value) {
      return ACTIONS;
    }

    return ACTIONS.filter((item) =>
      `${item.label} ${item.hint} ${item.keywords}`
        .toLowerCase()
        .includes(value)
    );
  }, [query]);

  useEffect(() => {
    if (!open) {
      return;
    }

    setQuery("");
    setActive(0);

    const timer =
      window.setTimeout(() => {
        inputRef.current?.focus();
      }, 30);

    return () =>
      window.clearTimeout(timer);
  }, [open]);

  useEffect(() => {
    if (!open) {
      return undefined;
    }

    function handleKeyDown(event) {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose?.();
      }

      if (event.key === "ArrowDown") {
        event.preventDefault();

        setActive((current) =>
          Math.min(
            current + 1,
            Math.max(
              results.length - 1,
              0
            )
          )
        );
      }

      if (event.key === "ArrowUp") {
        event.preventDefault();

        setActive((current) =>
          Math.max(current - 1, 0)
        );
      }

      if (event.key === "Enter") {
        event.preventDefault();

        const item =
          results[active];

        if (!item) {
          return;
        }

        navigate(item.to);
        onClose?.();
      }
    }

    window.addEventListener(
      "keydown",
      handleKeyDown
    );

    return () => {
      window.removeEventListener(
        "keydown",
        handleKeyDown
      );
    };
  }, [
    open,
    results,
    active,
    navigate,
    onClose,
  ]);

  if (!open) {
    return null;
  }

  return (
    <div
      className="command-backdrop"
      onMouseDown={(event) => {
        if (
          event.target ===
          event.currentTarget
        ) {
          onClose?.();
        }
      }}
    >
      <section
        className="command-palette"
        role="dialog"
        aria-modal="true"
        aria-label="Research command palette"
      >
        <div className="command-search-row">
          <Search size={19} />

          <input
            ref={inputRef}
            value={query}
            onChange={(event) => {
              setQuery(
                event.target.value
              );

              setActive(0);
            }}
            placeholder="Search commands..."
            autoComplete="off"
          />

          <kbd>
            <Command size={11} />
            K
          </kbd>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
          >
            <X size={17} />
          </button>
        </div>

        <div className="command-list">
          {results.length === 0 ? (
            <div className="command-empty">
              No research command matches
              “{query}”.
            </div>
          ) : (
            results.map(
              (item, index) => {
                const Icon =
                  item.icon;

                return (
                  <button
                    type="button"
                    className={`command-item ${
                      index === active
                        ? "command-item-active"
                        : ""
                    }`}
                    key={item.id}
                    onMouseEnter={() =>
                      setActive(index)
                    }
                    onClick={() => {
                      navigate(item.to);
                      onClose?.();
                    }}
                  >
                    <span className="command-item-icon">
                      <Icon size={18} />
                    </span>

                    <span className="command-item-copy">
                      <strong>
                        {item.label}
                      </strong>

                      <small>
                        {item.hint}
                      </small>
                    </span>

                    <ArrowRight
                      size={16}
                    />
                  </button>
                );
              }
            )
          )}
        </div>

        <footer className="command-footer">
          <span>
            <kbd>↑</kbd>
            <kbd>↓</kbd>
            Navigate
          </span>

          <span>
            <kbd>Enter</kbd>
            Open
          </span>

          <span>
            <kbd>Esc</kbd>
            Close
          </span>
        </footer>
      </section>
    </div>
  );
}