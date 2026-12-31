import type { WorkbenchItemState } from "../../types/figures";
import { parseFigureSvg } from "./workbenchArtwork";

type ProjectFigure = Omit<WorkbenchItemState, "key" | "sourceWorkId" | "sourceFigId" | "dirty" | "previewUrl" | "hasPythonSource">;
const FORMAT = "mathagent-figure-workbench";

export function serializeWorkbenchProject(item: WorkbenchItemState, contents: Partial<ProjectFigure> = {}): string {
  const { key, sourceWorkId, sourceFigId, dirty, previewUrl, hasPythonSource, ...figure } = item;
  return JSON.stringify({ format: FORMAT, version: 1, figure: { ...figure, ...contents } }, null, 2);
}

function stripActiveContent(root: ParentNode) {
  root.querySelectorAll("script, iframe, frame, object, embed, base, form, meta[http-equiv], link, animate, set")
    .forEach((element) => element.remove());
  root.querySelectorAll("*").forEach((element) => {
    for (const attr of Array.from(element.attributes)) {
      const value = attr.value.trim();
      if (/^on/i.test(attr.name) || attr.name === "srcdoc" || attr.name === "srcset" ||
          (/^(href|src|xlink:href|action|formaction)$/i.test(attr.name) &&
           !value.startsWith("#") && !/^data:image\/(?:png|jpeg|gif|webp);base64,/i.test(value))) {
        element.removeAttribute(attr.name);
      }
    }
  });
}

export function readWorkbenchProject(text: string): ProjectFigure {
  const data = JSON.parse(text);
  const figure = data?.figure as ProjectFigure | undefined;
  if (data?.format !== FORMAT || data.version !== 1 || !figure || typeof figure.title !== "string"
      || typeof figure.caption !== "string" || typeof figure.paletteId !== "string"
      || typeof figure.cmapId !== "string" || !Array.isArray(figure.annotations)) {
    throw new Error("需要 MathAgent 导出的工程 JSON 文件");
  }
  if (figure.mode === "scene") {
    if (!figure.scene || !Array.isArray(figure.scene.nodes) || !Array.isArray(figure.scene.edges)
        || !Array.isArray(figure.scene.groups) || !(figure.scene.canvas?.w > 0) || !(figure.scene.canvas?.h > 0)) {
      throw new Error("流程图工程缺少画布或图层");
    }
  } else if (figure.mode === "html_live" && typeof figure.htmlContent === "string") {
    const doc = new DOMParser().parseFromString(figure.htmlContent, "text/html");
    stripActiveContent(doc);
    figure.htmlContent = "<!doctype html>" + doc.documentElement.outerHTML;
  } else if (figure.mode === "data" && typeof figure.svgContent === "string") {
    const root = parseFigureSvg(figure.svgContent);
    stripActiveContent(root.ownerDocument);
    figure.svgContent = new XMLSerializer().serializeToString(root);
  } else {
    throw new Error("工程文件缺少可恢复的图件内容");
  }
  return figure;
}
