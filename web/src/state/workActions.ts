/* Pure immutable state transforms for workspace stage progression, revisions, composer edits, and local sessions. */

import { DEFAULT_CONTESTS, STAGES } from "../data/constants";
import { nowHms } from "../lib/format";
import type {
  ComposerQuote,
  ComposerRegion,
  ConfirmMode,
  DragItem,
  DraftUploadItem,
  PaletteId,
  RevisionItem,
  StageId,
  WorkItem,
} from "../types/studio";

export interface ViewerPatch {
  projectId?: string;
  fileId?: string;
  winId?: string;
  figId?: string;
  content?: string;
  caption?: string;
  tplId?: string;
  palette?: PaletteId;
  previewUrl?: string;
}

export function addTokensToWork(w: WorkItem, stageId: StageId, input: number, cached: number, output: number): WorkItem {
  const idx = Math.max(0, Math.min(4, Number(stageId.replace("U", "")) - 1));
  const nextStages = [...(w.tokens?.stages || [0, 0, 0, 0, 0])];
  nextStages[idx] = (nextStages[idx] || 0) + input + cached + output;
  return {
    ...w,
    tokens: {
      input: (w.tokens?.input || 0) + input,
      cached: (w.tokens?.cached || 0) + cached,
      output: (w.tokens?.output || 0) + output,
      stages: nextStages,
    },
  };
}

export function repopConfirmOnWork(w: WorkItem): WorkItem {
  const existing = w.messages.find((m) => m.type === "confirm");
  if (!existing || existing.type !== "confirm") return w;
  const stg = existing.stage || w.currentStage;
  const curIdx = STAGES.findIndex((s) => s.id === stg);
  const nextStg = curIdx >= 0 && curIdx < STAGES.length - 1 ? STAGES[curIdx + 1] : null;
  const filtered = w.messages.filter((m) => m.type !== "confirm");
  return {
    ...w,
    messages: [
      ...filtered,
      {
        type: "confirm",
        stage: stg,
        remainingSec: 300,
        totalSec: 300,
        summary: nextStg
          ? `修改已生效，请再次确认。确认无误后将进入「${nextStg.num} ${nextStg.title}」，5 分钟无操作将自动推进。`
          : "修改已生效，请再次确认以完成最终交付，5 分钟无操作将自动完成。",
      },
    ],
  };
}

export function advanceWorkStage(w: WorkItem, reason: "manual" | "timeout"): WorkItem {
  const stagesDone = w.stagesDone.includes(w.currentStage) ? w.stagesDone : [...w.stagesDone, w.currentStage];
  const cleanedMsgs = w.messages
    .filter((m) => m.type !== "confirm")
    .map((m) => {
      if (m.type !== "steps") return m;
      return {
        ...m,
        live: false,
        open: false,
        title: m.live ? m.title.replace(/^正在运行/, "已完成").replace(/^已启动/, "已完成") : m.title,
      };
    });
  const curIdx = STAGES.findIndex((s) => s.id === w.currentStage);
  const nowStr = nowHms();
  if (curIdx >= 0 && curIdx < STAGES.length - 1) {
    const nextStg = STAGES[curIdx + 1];
    const initLog = { ts: nowStr, text: `已进入阶段 ${nextStg.num}（${nextStg.title}），正在载入上游产物与模型配置` };
    return {
      ...w,
      stagesDone,
      currentStage: nextStg.id,
      focusedStage: nextStg.id,
      status: "running",
      stageLogs: {
        ...w.stageLogs,
        [nextStg.id]: [...(w.stageLogs[nextStg.id] || []), initLog],
      },
      messages: [
        ...cleanedMsgs,
        {
          type: "agent",
          text:
            reason === "timeout"
              ? `等待 5 分钟无操作，已自动确认并进入阶段 ${nextStg.num}（${nextStg.title}）。`
              : `已确认，正在推进阶段 ${nextStg.num}（${nextStg.title}）。`,
        },
        {
          type: "steps",
          stage: nextStg.id,
          title: `正在运行阶段 ${nextStg.num}（${nextStg.title}）`,
          open: true,
          live: true,
          logs: [initLog],
        },
      ],
    };
  }
  return {
    ...w,
    stagesDone,
    status: "completed",
    messages: [
      ...cleanedMsgs,
      {
        type: "agent",
        text: reason === "timeout" ? "等待 5 分钟无操作，已自动确认并完成全部阶段交付。" : "已确认，全部阶段已完成交付。",
      },
    ],
  };
}

export function applyComposerSubmission(
  w: WorkItem,
  payload: {
    text: string;
    quotes: ComposerQuote[];
    regions: ComposerRegion[];
    slots: Array<{ items: DragItem[]; stackNo?: number }>;
  },
): { work: WorkItem; viewerPatches: ViewerPatch[] } {
  const { text, quotes, regions, slots } = payload;
  const replies: string[] = [];
  const viewerPatches: ViewerPatch[] = [];
  let nextFiles = [...w.files];
  let nextFigures = [...w.figures];
  let nextDocs = { ...w.stageDocs };
  const nextRevs = [...w.revisions];

  quotes.forEach((pq, idx) => {
    if (pq.sourceFile.startsWith("对话")) return; // chat quotations are read-only references, never file edits
    const directive = pq.note || text || "优化表述与细节";
    if (pq.fileId) {
      const f = nextFiles.find((x) => x.id === pq.fileId);
      if (f) {
        const prevContent = f.content || "";
        const nextContent = `${prevContent}\n\n> [已按指令修订 · ${pq.loc || "全文"}] ${directive}`;
        nextFiles = nextFiles.map((x) => (x.id === f.id ? { ...x, content: nextContent } : x));
        viewerPatches.push({ fileId: f.id, content: nextContent });
        nextRevs.unshift({
          id: `rev-file-${Date.now()}-${idx}`,
          time: "刚刚",
          stage: f.stage || "文件产出",
          fileId: f.id,
          sourceFile: f.name,
          summary: `修订「${f.name}」${pq.loc ? ` (${pq.loc})` : ""}：${directive}`,
          beforeContent: prevContent,
          afterContent: nextContent,
          undone: false,
        });
        replies.push(`已定位并更新「${f.name}」${pq.loc ? ` (${pq.loc})` : ""}（${directive}）。`);
      }
    } else {
      const stg = pq.stage || w.focusedStage;
      const doc = nextDocs[stg];
      if (doc && doc.sections.length > 0) {
        const secIdx = pq.sectionId
          ? doc.sections.findIndex((s) => s.id === pq.sectionId)
          : doc.sections.length - 1;
        const targetIdx = secIdx >= 0 ? secIdx : doc.sections.length - 1;
        const sec = doc.sections[targetIdx];
        const prevBody = sec.body;
        const nextBody = `${prevBody} 【已修订：${directive}】`;
        nextDocs = {
          ...nextDocs,
          [stg]: {
            ...doc,
            sections: doc.sections.map((s, i) => (i === targetIdx ? { ...s, body: nextBody, revised: true } : s)),
          },
        };
        nextRevs.unshift({
          id: `rev-${Date.now()}-${idx}`,
          time: "刚刚",
          stage: stg,
          sectionId: sec.id,
          sourceFile: pq.sourceFile,
          summary: `修订「${pq.sourceFile}」·「${sec.heading}」：${directive}`,
          beforeBody: prevBody,
          afterBody: nextBody,
          undone: false,
        });
      }
      replies.push(`已定位「${pq.sourceFile}」${pq.loc ? ` (${pq.loc})` : ""}并完成修改。`);
    }
  });

  regions.forEach((rg, idx) => {
    const targetFig = rg.figId ? nextFigures.find((f) => f.id === rg.figId) : null;
    if (targetFig) {
      const prevCap = targetFig.caption;
      const nextCap = `${prevCap} [已按定点修订：${rg.note}]`;
      nextFigures = nextFigures.map((f) => (f.id === targetFig.id ? { ...f, caption: nextCap } : f));
      viewerPatches.push({ winId: rg.winId, caption: nextCap });
      nextRevs.unshift({
        id: `rev-reg-${Date.now()}-${idx}`,
        time: "刚刚",
        stage: "论文配图",
        figId: targetFig.id,
        sourceFile: rg.sourceFile,
        regionLabel: rg.regionLabel,
        beforeCaption: prevCap,
        afterCaption: nextCap,
        summary: `定点修改「${rg.sourceFile}」(${rg.regionLabel})：${rg.note}`,
        undone: false,
      });
    }
    replies.push(`已定位「${rg.sourceFile}」中「${rg.regionLabel}」，完成修改：${rg.note}。`);
  });

  slots.forEach((sl, idx) => {
    if (sl.items.length > 1) {
      const stackTag = `叠放 ${sl.stackNo}`;
      const atlasItem = sl.items.find((x) => x.kind === "atlas");
      const figItem = sl.items.find((x) => x.kind === "figure");
      if (atlasItem && figItem) {
        const targetFig = nextFigures.find((f) => f.id === figItem.id);
        if (targetFig) {
          const prevTpl = targetFig.tplId;
          const prevPal = targetFig.palette;
          nextFigures = nextFigures.map((f) =>
            f.id === targetFig.id ? { ...f, tplId: atlasItem.tplId, palette: atlasItem.palette } : f,
          );
          viewerPatches.push({ figId: targetFig.id, tplId: atlasItem.tplId, palette: atlasItem.palette });
          nextRevs.unshift({
            id: `rev-fig-${Date.now()}-${idx}`,
            time: "刚刚",
            stage: "论文配图",
            figId: targetFig.id,
            sourceFile: targetFig.file,
            beforeTplId: prevTpl,
            beforePalette: prevPal,
            afterTplId: atlasItem.tplId,
            afterPalette: atlasItem.palette,
            summary: `${stackTag}：使用「${atlasItem.title}」重绘「${targetFig.file}」`,
            undone: false,
          });
        }
        replies.push(`${stackTag}：已按模板「${atlasItem.file}」重绘「${figItem.file}」。`);
      } else {
        replies.push(`${stackTag}：已联动处理 ${sl.items.map((x) => x.file || x.title).join(" + ")}。`);
      }
    } else {
      const only = sl.items[0];
      replies.push(`已定位「${only.file || only.title}」并按要求处理。`);
    }
  });

  if (!replies.length) {
    replies.push(`收到指令「${text}」，已结合当前「${w.focusedStage}」上下文同步更新。`);
  }

  let updated: WorkItem = {
    ...w,
    files: nextFiles,
    figures: nextFigures,
    stageDocs: nextDocs,
    revisions: nextRevs,
    messages: [...w.messages, { type: "agent", text: replies.join(" ") }],
  };
  updated = addTokensToWork(updated, w.focusedStage, 420, 2860, 680);
  return { work: repopConfirmOnWork(updated), viewerPatches };
}

export function applyRevisionUndo(w: WorkItem, rev: RevisionItem): WorkItem {
  let nextFiles = w.files;
  let nextDocs = w.stageDocs;
  let nextFigs = w.figures;

  if (rev.fileId && rev.beforeContent !== undefined) {
    nextFiles = w.files.map((f) => (f.id === rev.fileId ? { ...f, content: rev.beforeContent! } : f));
  }
  if (rev.sectionId && rev.beforeBody !== undefined) {
    const stgKey = rev.stage as StageId;
    const doc = w.stageDocs[stgKey];
    if (doc) {
      nextDocs = {
        ...w.stageDocs,
        [stgKey]: {
          ...doc,
          sections: doc.sections.map((s) =>
            s.id === rev.sectionId ? { ...s, body: rev.beforeBody!, revised: false } : s,
          ),
        },
      };
    }
  }
  if (rev.figId) {
    nextFigs = w.figures.map((fig) =>
      fig.id === rev.figId
        ? {
            ...fig,
            tplId: rev.beforeTplId ?? fig.tplId,
            palette: rev.beforePalette ?? fig.palette,
            caption: rev.beforeCaption !== undefined ? rev.beforeCaption : fig.caption,
          }
        : fig,
    );
  }

  return repopConfirmOnWork({
    ...w,
    files: nextFiles,
    stageDocs: nextDocs,
    figures: nextFigs,
    revisions: w.revisions.map((r) => (r.id === rev.id ? { ...r, undone: true } : r)),
  });
}

export function applyAtlasRedraw(w: WorkItem, figId: string, atlasItem: DragItem): WorkItem {
  const fig = w.figures.find((f) => f.id === figId);
  if (!fig) return w;
  return repopConfirmOnWork({
    ...w,
    figures: w.figures.map((f) =>
      f.id === fig.id ? { ...f, tplId: atlasItem.tplId, palette: atlasItem.palette } : f,
    ),
    revisions: [
      {
        id: `rev-redraw-${Date.now()}`,
        time: "刚刚",
        stage: "论文配图",
        figId: fig.id,
        sourceFile: fig.file,
        beforeTplId: fig.tplId,
        beforePalette: fig.palette,
        afterTplId: atlasItem.tplId,
        afterPalette: atlasItem.palette,
        summary: `使用模板「${atlasItem.title}」重绘「${fig.file || fig.title}」`,
        undone: false,
      },
      ...w.revisions,
    ],
    messages: [
      ...w.messages,
      { type: "agent", text: `已按模板「${atlasItem.file}」完成「${fig.file || fig.title}」重绘。` },
    ],
  });
}

export function createLocalFallbackWork(params: {
  workName: string;
  contestId: string;
  confirmMode: ConfirmMode;
  outputDir: string;
  draftUploads: DraftUploadItem[];
  palette: PaletteId;
}): WorkItem {
  const contestObj = DEFAULT_CONTESTS.find((c) => c.id === params.contestId) || DEFAULT_CONTESTS[1];
  const outDir = `${params.outputDir.replace(/[\\/]+$/, "")}\\${params.workName.replace(/\s+/g, "_")}`;
  return {
    id: `work-${Date.now()}`,
    name: params.workName,
    contestId: params.contestId,
    contestLabel: contestObj.short,
    status: "running",
    currentStage: "U1",
    focusedStage: "U1",
    asideTab: "stage-detail",
    confirmMode: params.confirmMode,
    outputDir: outDir,
    isDemo: true,
    cache: { hitRate: 82, savedPct: 60, contextPct: 14, stages: [82, 0, 0, 0, 0] },
    tokens: { input: 3200, cached: 9800, output: 1600, stages: [14600, 0, 0, 0, 0] },
    stagesDone: [],
    stageDurations: { U1: 1, U2: 0, U3: 0, U4: 0, U5: 0 },
    logCursor: 0,
    stageLogs: {
      U1: [
        { ts: "刚刚", text: `创建独立本地文件夹：${outDir}` },
        { ts: "刚刚", text: "正在解析赛题 PDF 与数据附件..." },
      ],
      U2: [],
      U3: [],
      U4: [],
      U5: [],
    },
    stageDocs: {
      U1: {
        sourceFile: "01_审题与数据报告.md",
        title: "U1 审题定纲 · 正在解析赛题文件夹",
        sections: [
          {
            id: "n1",
            heading: "1. 已载入文件",
            body: `已读取 ${params.draftUploads.length} 份赛题与数据文件，正在生成问题拆解与数据核验报告。`,
          },
        ],
      },
      U2: { sourceFile: "02_建模推导.md", title: "U2 建模推导（待执行）", sections: [{ id: "n2", heading: "等待阶段 1 完成", body: "即将构建数学模型。" }] },
      U3: { sourceFile: "03_求解验证.md", title: "U3 求解验证（待执行）", sections: [{ id: "n3", heading: "等待阶段 2 完成", body: "即将启动求解与灵敏度验证。" }] },
      U4: { sourceFile: "04_论文绘图.md", title: "U4 论文绘图（待执行）", sections: [{ id: "n4", heading: "等待阶段 3 完成", body: "即将生成论文矢量配图。" }] },
      U5: { sourceFile: "05_排版成稿.md", title: "U5 排版成稿（待执行）", sections: [{ id: "n5", heading: "等待阶段 4 完成", body: "即将完成论文成稿。" }] },
    },
    messages: [
      { type: "user", text: `开始建模：${params.workName}（已上传 ${params.draftUploads.length} 个文件）` },
      {
        type: "steps",
        stage: "U1",
        title: "已启动阶段 1（审题定纲）",
        open: true,
        live: true,
        logs: [
          { ts: "刚刚", text: `创建独立本地文件夹：${outDir}` },
          { ts: "刚刚", text: "正在解析赛题 PDF 与数据附件..." },
        ],
      },
    ],
    figures: [
      {
        id: "nf1",
        file: "figures/fig1_roadmap_pipeline.svg",
        stage: "阶段 1",
        section: "第 1.1 节",
        format: "SVG / PDF · 300 DPI",
        size: "124 KB",
        title: "图 1：总体建模技术路线图",
        tplId: "roadmap-pipeline",
        palette: params.palette,
        caption: "初始技术路线规划。",
      },
    ],
    files: [
      {
        id: "nf-1",
        name: "01_审题与数据报告.md",
        kind: "报告",
        size: "生成中",
        stage: "阶段 1",
        content: "# 01 审题与数据报告\n\n正在解析上传的赛题文件夹...",
      },
    ],
    revisions: [],
  };
}
