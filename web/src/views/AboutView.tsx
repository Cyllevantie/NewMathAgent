/* Studio about and documentation placeholder view. */

export function AboutView() {
  return (
    <div className="scroll-page">
      <div className="page-inner" style={{ maxWidth: 700 }}>
        <div className="card" style={{ padding: 36, textAlign: "center" }}>
          <div
            className="brand-mark"
            style={{ width: 46, height: 46, fontSize: 17, margin: "0 auto 14px" }}
          >
            MA
          </div>
          <h1 style={{ margin: "0 0 8px", fontFamily: "var(--font-display)", fontSize: 22 }}>
            关于 MathAgent Studio
          </h1>
          <p className="muted" style={{ margin: 0 }}>
            面向数学建模全流程的协作工作台，支持五阶段任务推进、交互式配图标注与本地产物管理。
          </p>
        </div>
      </div>
    </div>
  );
}
