/** Root application shell coordinating Lobby, 5-Unit Workbench, Assistant, Figure Library, and Settings. */

import { useEffect, useState } from "react";
import { api } from "./api/client";
import type { HealthInfo, WorkspaceListResponse } from "./api/types";
import { CreateProjectModal } from "./components/CreateProjectModal";
import { EngineBanner } from "./components/EngineBanner";
import { Sidebar, type NavView } from "./components/Sidebar";
import { AssistantView } from "./views/AssistantView";
import { FigureLibraryView } from "./views/FigureLibraryView";
import { LobbyView } from "./views/LobbyView";
import { SettingsView } from "./views/SettingsView";
import { WorkbenchView } from "./views/WorkbenchView";

export function App() {
  const [view, setView] = useState<NavView>("lobby");
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    window.localStorage.getItem("nma_theme") === "dark" ? "dark" : "light",
  );
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [workspaces, setWorkspaces] = useState<WorkspaceListResponse | null>(null);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [contest, setContest] = useState("all");
  const [createOpen, setCreateOpen] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    window.localStorage.setItem("nma_theme", theme);
  }, [theme]);

  const loadWorkspaces = async () => {
    try {
      const res = await api.listWorkspaces({ q: search, category, contest });
      setWorkspaces(res);
    } catch {
      // Backend might still be starting in dev mode.
    }
  };

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
  }, []);

  useEffect(() => {
    loadWorkspaces();
  }, [search, category, contest]);

  const openWorkspace = (projectId: string) => {
    setActiveProjectId(projectId);
    setView("workbench");
  };

  const activeWs = workspaces?.items.find((w) => w.project_id === activeProjectId);

  return (
    <div className="app-shell">
      <Sidebar
        activeView={view}
        onSelectView={(v) => setView(v)}
        workspaces={workspaces?.items || []}
        activeProjectId={activeProjectId}
        onOpenWorkspace={openWorkspace}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
      />

      <div className="main-area">
        <EngineBanner health={health} activeProjectName={activeWs?.name} />

        <main className="page-scroll">
          {view === "lobby" && (
            <LobbyView
              data={workspaces}
              search={search}
              onSearchChange={setSearch}
              category={category}
              onCategoryChange={setCategory}
              contest={contest}
              onContestChange={setContest}
              onOpenWorkspace={openWorkspace}
              onOpenCreateModal={() => setCreateOpen(true)}
              onRefresh={loadWorkspaces}
            />
          )}

          {view === "workbench" && activeProjectId && (
            <WorkbenchView
              projectId={activeProjectId}
              onBack={() => {
                setView("lobby");
                loadWorkspaces();
              }}
            />
          )}

          {view === "assistant" && (
            <AssistantView
              workspaces={workspaces?.items || []}
              activeProjectId={activeProjectId}
              onSelectProject={setActiveProjectId}
            />
          )}

          {view === "figures" && <FigureLibraryView activeProjectId={activeProjectId} />}

          {view === "settings" && <SettingsView onBack={() => setView(activeProjectId ? "workbench" : "lobby")} />}
        </main>
      </div>

      <CreateProjectModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onCreated={(pid) => {
          loadWorkspaces();
          openWorkspace(pid);
        }}
      />
    </div>
  );
}
