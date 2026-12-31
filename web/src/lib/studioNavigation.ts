import type { AsideTabId, StageId, ViewId } from "../types/studio";

const views: ViewId[] = ["workbench", "new-chat", "portfolio", "atlas", "figure-workbench", "about"];
const stages: StageId[] = ["U1", "U2", "U3", "U4", "U5"];
const panels: AsideTabId[] = ["stage-detail", "figures", "files", "revisions"];

export interface StudioLocation {
  view: ViewId;
  workId: string;
  stage?: StageId;
  panel?: AsideTabId;
  fileId?: string;
  aside?: "open" | "closed";
}

export function readStudioLocation(hash: string): StudioLocation | null {
  const params = new URLSearchParams(hash.slice(1));
  const view = params.get("view") as ViewId;
  if (!views.includes(view)) return null;
  const workId = params.get("work") || "";
  const stage = params.get("stage") as StageId;
  const panel = params.get("panel") as AsideTabId;
  const aside = params.get("aside");
  return {
    view, workId, stage: stages.includes(stage) ? stage : undefined,
    panel: panels.includes(panel) ? panel : undefined, fileId: params.get("file") || undefined,
    ...(aside === "open" || aside === "closed" ? { aside } : {}),
  };
}

export function studioLocationHash(location: StudioLocation): string {
  const params = new URLSearchParams({ view: location.view });
  if (location.workId) params.set("work", location.workId);
  if (location.stage) params.set("stage", location.stage);
  if (location.panel) params.set("panel", location.panel);
  if (location.fileId) params.set("file", location.fileId);
  if (location.aside) params.set("aside", location.aside);
  return "#" + params.toString();
}
