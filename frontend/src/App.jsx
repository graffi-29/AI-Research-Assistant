import { useEffect, useMemo, useState } from "react";
import {
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Navbar from "./components/Navbar";
import CommandPalette from "./components/CommandPalette";

import Dashboard from "./pages/Dashboard";
import Upload from "./pages/Upload";
import Library from "./pages/Library";
import Paper from "./pages/Paper";
import Assistant from "./pages/Assistant";
import Search from "./pages/Search";

function AppLayout() {
  const location = useLocation();

  const [paletteOpen, setPaletteOpen] = useState(false);
  const [theme, setTheme] = useState(() => {
    const savedTheme = localStorage.getItem("researchai.theme");
    if (savedTheme) return savedTheme;

    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    return prefersDark ? "midnight" : "aurora";
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("researchai.theme", theme);
  }, [theme]);

  /*
   * Global keyboard shortcuts
   *
   * Ctrl + K
   * Cmd  + K
   *
   * opens the ResearchAI command palette.
   */
  useEffect(() => {
    function handleKeyDown(event) {
      const isCommandShortcut =
        (event.ctrlKey || event.metaKey) &&
        event.key.toLowerCase() === "k";

      if (isCommandShortcut) {
        event.preventDefault();

        setPaletteOpen(true);
      }

      if (event.key === "Escape") {
        setPaletteOpen(false);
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
  }, []);

  /*
   * Smoothly return to the top whenever
   * the research workspace changes.
   */
  useEffect(() => {
    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }, [location.pathname]);

  const isPaperPage =
    location.pathname.startsWith("/paper/");

  return (
    <div className="app-shell">
      {/* Ambient ResearchOS background */}
      <div className="ambient-orb ambient-orb-one" />
      <div className="ambient-orb ambient-orb-two" />
      <div className="ambient-orb ambient-orb-three" />

      <Sidebar
        onCommand={() =>
          setPaletteOpen(true)
        }
      />

      <div className="app-main">
        <Navbar
          theme={theme}
          onToggleTheme={() =>
            setTheme((current) =>
              current === "midnight" ? "aurora" : "midnight"
            )
          }
          onCommand={() =>
            setPaletteOpen(true)
          }
        />

        <main
          className="page-container"
          key={location.pathname}
        >
          <Routes>
            <Route
              path="/"
              element={
                <Navigate
                  to="/dashboard"
                  replace
                />
              }
            />

            <Route
              path="/dashboard"
              element={<Dashboard />}
            />

            <Route
              path="/upload"
              element={<Upload />}
            />

            <Route
              path="/library"
              element={<Library />}
            />

            <Route
              path="/paper/:paperId"
              element={<Paper />}
            />

            <Route
              path="/assistant"
              element={<Assistant />}
            />

            <Route
              path="/search"
              element={<Search />}
            />

            <Route
              path="*"
              element={
                <Navigate
                  to="/dashboard"
                  replace
                />
              }
            />
          </Routes>
        </main>
      </div>

      {isPaperPage && (
        <div className="page-glow page-glow-paper" />
      )}

      <CommandPalette
        open={paletteOpen}
        onClose={() =>
          setPaletteOpen(false)
        }
      />
    </div>
  );
}

export default function App() {
  return <AppLayout />;
}