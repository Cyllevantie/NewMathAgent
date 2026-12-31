/* Studio about view: version/update state, workflow overview, and interaction reference. */

import { useStudio } from "../state/StudioContext";

export function AboutView() {
  const { updateStatus: versionInfo, updateChecking, updateCheckError, lastSuccessfulUpdateCheck, checkForUpdates } = useStudio();
  return (
    <div className="scroll-page">
      <div className="page-inner" style={{ maxWidth: 760, display: "flex", flexDirection: "column", gap: 14 }}>
        <div className="card" style={{ padding: 28, textAlign: "center" }}>
          <div className="brand-mark" style={{ width: 46, height: 46, fontSize: 17, margin: "0 auto 14px" }}>
            MA
          </div>
          <h1 style={{ margin: "0 0 8px", fontFamily: "var(--font-display)", fontSize: 22 }}>
            关于 MathAgent Studio
          </h1>
          <p className="muted" style={{ margin: 0 }}>
            面向数学建模全流程的协作工作台，支持五阶段任务推进、交互式配图标注与本地产物管理。
          </p>
          <div className="muted" style={{ marginTop: 12, fontSize: 12 }} role="status">
            {versionInfo?.branch && <div>分支 {versionInfo.branch} · 本地提交 {versionInfo.local_short_sha || "未记录"}</div>}
            {updateChecking ? "正在检查更新…" : updateCheckError ? `检查失败。${updateCheckError}` : versionInfo?.ok
              ? versionInfo.has_update ? `有 ${versionInfo.behind_count || 1} 个可用更新提交` : "当前分支已是最新"
              : "等待检查更新"}
            {lastSuccessfulUpdateCheck && <div>上次成功检查 {new Date(lastSuccessfulUpdateCheck).toLocaleString()}</div>}
          </div>
          <button type="button" className="btn btn-sm" disabled={updateChecking} onClick={() => void checkForUpdates({ force: true })}>
            {updateCheckError ? "重新检查更新" : "检查更新"}
          </button>
        </div>

        <div className="card">
          <strong style={{ fontSize: 14 }}>五阶段流程与人工确认</strong>
          <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.75, marginTop: 6 }}>
            U1 审题定纲 → U2 建模推导 → U3 求解验证 → U4 论文绘图 → U5 排版成稿。
            在「人工确认」模式下每个阶段完成后会弹出确认卡（默认倒计时 5 分钟），你可以随时暂停倒计时、与讨论子代理沟通或发送局部修改指令后再推进。
          </div>
        </div>

        <div className="card">
          <strong style={{ fontSize: 14 }}>常用交互速查</strong>
          <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.8, marginTop: 6 }}>
            <div>· 文本选择：在阶段报告、文件预览或对话回复中选中文字，点上方浮出的「引用到输入框 / 让 Agent 修改这段」。</div>
            <div>· 图上标注：在「论文配图」中打开图片，点选或拖拽框选区域并填写修改要求；再点发送会自动路由到配图重生成。</div>
            <div>· 拖拽与浮窗：把配图卡拖进输入栏，或拖到另一张图上按模板重绘；拖出页签或侧边栏图标可弹出独立浮窗。</div>
            <div>· 图工作台：Ctrl+Z / Ctrl+Y 撤销恢复，方向键微调（Shift×5），双击改字，Delete 删除选中元素。</div>
            <div>· 模型配置：左下角「设置」可配置全局默认模型卡片与各阶段路由；在工作台内打开则保存为当前工作区独立配置，互不影响。</div>
          </div>
        </div>
      </div>
    </div>
  );
}
