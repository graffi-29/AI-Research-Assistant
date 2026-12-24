import {
  Bell,
  Command,
  MoonStar,
  Search,
  Sparkles,
  SunMedium,
} from "lucide-react";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import { useNavigate } from "react-router-dom";

export default function Navbar({
  onCommand,
  onToggleTheme,
  theme,
}) {
  const navigate = useNavigate();

  const [query, setQuery] =
    useState("");

  const inputRef = useRef(null);

  useEffect(() => {
    function focusSearch() {
      inputRef.current?.focus();
    }

    window.addEventListener(
      "research:focus-search",
      focusSearch
    );

    return () => {
      window.removeEventListener(
        "research:focus-search",
        focusSearch
      );
    };
  }, []);

  function handleSearch(event) {
    event.preventDefault();

    const value =
      query.trim();

    if (!value) {
      return;
    }

    navigate(
      `/search?q=${encodeURIComponent(
        value
      )}`
    );
  }

  return (
    <header className="navbar">
      <div className="navbar-left">
        <div className="workspace-title">
          <strong>
            ResearchAI
          </strong>

          <span>
            AI-powered research workspace
          </span>
        </div>
      </div>

      <form
        className="global-search global-search-premium"
        onSubmit={handleSearch}
      >
        <Search size={17} />

        <input
          ref={inputRef}
          value={query}
          onChange={(event) =>
            setQuery(
              event.target.value
            )
          }
          placeholder="Search papers, concepts, methods..."
          aria-label="Search research library"
        />

        <button
          type="button"
          className="search-shortcut search-shortcut-button"
          onClick={onCommand}
          aria-label="Open command palette"
        >
          <Command size={11} />
          K
        </button>
      </form>

      <div className="navbar-actions">
        <button
          className="navbar-icon-button navbar-icon-ai"
          onClick={() =>
            navigate("/assistant")
          }
          title="Open AI Assistant"
        >
          <Sparkles size={18} />
        </button>

        <button
          className="navbar-icon-button"
          onClick={onToggleTheme}
          title={theme === "midnight" ? "Switch to aurora theme" : "Switch to midnight theme"}
          aria-label="Toggle theme"
        >
          {theme === "midnight" ? <SunMedium size={17} /> : <MoonStar size={17} />}
        </button>

        <button
          className="navbar-icon-button"
          onClick={() =>
            window.dispatchEvent(
              new CustomEvent(
                "research:focus-search"
              )
            )
          }
          title="Focus search"
        >
          <Search size={17} />
        </button>

        <button
          className="navbar-icon-button"
          title="Notifications"
        >
          <Bell size={18} />
        </button>

        <div className="profile-button">
          <div className="profile-avatar">
            R
          </div>

          <span>
            Researcher
          </span>

          <div className="profile-status" />
        </div>
      </div>
    </header>
  );
}