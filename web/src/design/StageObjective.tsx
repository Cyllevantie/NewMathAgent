import type { StageId, WorkItem } from "../types/studio";

const stageContent: Record<StageId, { objective: string; deliverable: string }> = {
  U1: { objective: "明确题意、约束与数据边界", deliverable: "任务分解与数据核验" },
  U2: { objective: "把假设写成可检验的模型", deliverable: "模型、公式与符号表" },
  U3: { objective: "验证候选解与边界条件", deliverable: "计算结果与验证记录" },
  U4: { objective: "把计算结论转成论文配图", deliverable: "图件与图注" },
  U5: { objective: "核对图表、公式与交付材料", deliverable: "终稿与支持材料" },
};

export function StageObjective({ stage, work, onFiles, beforeFocusConfirm }: {
  stage: StageId;
  work: WorkItem;
  onFiles: () => void;
  beforeFocusConfirm: () => void;
}) {
  const info = stageContent[stage];
  const confirming = work.messages.some((message) => message.type === "confirm" && message.stage === stage);
  const isFigureStage = stage === "U4";
  const count = isFigureStage ? work.figures.length :
    work.files.filter((file) => file.stage === stage || file.stage === "阶段 " + stage[1]).length;

  return (
    <div className="objective">
      <div>
        <div className="overline">{stage} · 阶段目标</div>
        <strong>{info.objective}</strong>
      </div>
      <div className="objective-actions">
        {confirming && <button type="button" className="btn btn-soft btn-sm" onClick={() => {
          beforeFocusConfirm();
          requestAnimationFrame(() => {
            const card = document.querySelector<HTMLElement>("#chat-stream .confirm-card");
            card?.scrollIntoView({ block: "nearest" });
            card?.focus({ preventScroll: true });
          });
        }}>查看确认卡</button>}
        <button type="button" className="btn btn-sm" onClick={onFiles}>{isFigureStage ? "论文配图" : "查看产出"}{count > 0 && " · " + count}</button>
      </div>
      <small>{count ? "产出" : "预期产出"}　{info.deliverable}</small>
    </div>
  );
}
