import { useStudio } from "../state/StudioContext";

export function AboutView() {
  const { updateStatus, updateChecking, updateCheckError, lastSuccessfulUpdateCheck, checkForUpdates } = useStudio();

  return (
    <section className="about-view" aria-label="关于 MathAgent Studio">
      <iframe className="about-document" title="MathAgent Studio 项目介绍" src="/assets/studio/about/about.html" />
      <footer className="about-version">
        <div role="status">
          <strong>本地版本 {updateStatus?.local_short_sha || "待检查"}</strong>
          {updateStatus?.branch && <span>{updateStatus.branch}</span>}
          {updateChecking ? <span>正在检查…</span> : updateCheckError ? <span>{updateCheckError}</span> :
            updateStatus?.ok && <span>{updateStatus.has_update ? "有可用更新" : "当前分支已是最新"}</span>}
          {!!lastSuccessfulUpdateCheck && <time>上次检查 {new Date(lastSuccessfulUpdateCheck).toLocaleString()}</time>}
        </div>
        <button type="button" className="btn btn-sm" disabled={updateChecking}
          onClick={() => void checkForUpdates({ force: true })}>{updateCheckError ? "重新检查" : "检查更新"}</button>
      </footer>
    </section>
  );
}
