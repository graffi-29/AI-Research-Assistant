import {
  Activity,
  BarChart3,
  BookOpen,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  Command,
  FileUp,
  HelpCircle,
  Search,
  Settings,
} from "lucide-react";

import { NavLink } from "react-router-dom";

import {
  useEffect,
  useState,
} from "react";

const navigation = [
  {
    label: "Dashboard",
    description: "Research overview",
    icon: BarChart3,
    to: "/dashboard",
  },
  {
    label: "Upload Paper",
    description: "Import research",
    icon: FileUp,
    to: "/upload",
  },
  {
    label: "Research Library",
    description: "Your papers",
    icon: BookOpen,
    to: "/library",
  },
  {
    label: "AI Assistant",
    description: "Ask your research",
    icon: BrainCircuit,
    to: "/assistant",
  },
  {
    label: "Semantic Search",
    description: "Search by meaning",
    icon: Search,
    to: "/search",
  },
];

export default function Sidebar({
  onCommand,
}) {
  const [collapsed, setCollapsed] =
    useState(() =>
      localStorage.getItem(
        "researchai.sidebar"
      ) === "collapsed"
    );

  useEffect(() => {
    localStorage.setItem(
      "researchai.sidebar",
      collapsed
        ? "collapsed"
        : "expanded"
    );
  }, [collapsed]);

  return (
    <aside
      className={`sidebar ${
        collapsed
          ? "sidebar-collapsed"
          : ""
      }`}
    >
      <div className="sidebar-top">
        <NavLink
          to="/dashboard"
          className="brand"
        >
          <div className="brand-mark">
            <BrainCircuit size={22} />
          </div>

          {!collapsed && (
            <div className="brand-copy">
              <strong>
                ResearchAI
              </strong>

              <span>
                RESEARCH INTELLIGENCE
              </span>
            </div>
          )}
        </NavLink>

        <button
          className="collapse-button"
          onClick={() =>
            setCollapsed(
              (value) => !value
            )
          }
          aria-label={
            collapsed
              ? "Expand sidebar"
              : "Collapse sidebar"
          }
        >
          {collapsed ? (
            <ChevronRight size={17} />
          ) : (
            <ChevronLeft size={17} />
          )}
        </button>
      </div>

      <div className="sidebar-section">
        {!collapsed && (
          <div className="sidebar-label">
            WORKSPACE
          </div>
        )}

        <nav className="sidebar-nav">
          {navigation.map(
            (item) => {
              const Icon =
                item.icon;

              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({
                    isActive,
                  }) =>
                    `sidebar-link ${
                      isActive
                        ? "sidebar-link-active"
                        : ""
                    }`
                  }
                  title={
                    collapsed
                      ? item.label
                      : undefined
                  }
                >
                  <span className="sidebar-icon">
                    <Icon size={19} />
                  </span>

                  {!collapsed && (
                    <span className="sidebar-link-content">
                      <strong>
                        {item.label}
                      </strong>

                      <small>
                        {item.description}
                      </small>
                    </span>
                  )}
                </NavLink>
              );
            }
          )}
        </nav>
      </div>

      <div className="sidebar-bottom">
        <button
          className="sidebar-command"
          onClick={onCommand}
          title="Command palette"
        >
          <span>
            <Command size={15} />

            {!collapsed &&
              "Command palette"}
          </span>

          {!collapsed && (
            <kbd>⌘K</kbd>
          )}
        </button>

        <div className="sidebar-mini-card">
          <div className="mini-card-icon">
            <Activity size={16} />
          </div>

          {!collapsed && (
            <div>
              <strong>
                System operational
              </strong>

              <span>
                RAG engine ready
              </span>
            </div>
          )}
        </div>

        {!collapsed && (
          <div className="sidebar-footer-links">
            <button>
              <Settings size={16} />
              Settings
            </button>

            <button>
              <HelpCircle size={16} />
              Help & Documentation
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}