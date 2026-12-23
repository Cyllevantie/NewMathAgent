import { useEffect, useState } from "react";
import { Icon } from "../common/Icon";

export function ImagePreview({ url, name, download }: { url: string; name: string; download: string }) {
  const [src, setSrc] = useState("");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [size, setSize] = useState("");
  const [zoom, setZoom] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let localUrl = "";
    setSrc("");
    setError("");
    setSize("");
    setZoom(0);
    async function load() {
      const response = await fetch(url, { signal: controller.signal, cache: "no-store" });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(typeof data.detail === "string" ? data.detail : "图片读取失败，HTTP " + response.status);
      }
      const blob = await response.blob();
      if (controller.signal.aborted) return;
      if (!blob.size) throw new Error("图片文件为空。");
      localUrl = URL.createObjectURL(blob);
      setSrc(localUrl);
    }
    load().catch(err => { if (!controller.signal.aborted) setError(err.message || "图片加载失败。"); });
    return () => {
      controller.abort();
      if (localUrl) URL.revokeObjectURL(localUrl);
    };
  }, [url, attempt]);
  if (error) return <div className="file-viewer-error" role="alert">
    <strong>暂时无法预览这张图片</strong><span>{error}</span>
    <div className="preview-controls"><button className="btn btn-sm" onClick={() => setAttempt(v => v + 1)}>重试</button>
      <a className="btn btn-sm" href={download} download>下载原图</a></div>
  </div>;
  return <div className="image-reader">
    <div className="image-viewport">
      {!size && <div className="file-viewer-hint" role="status">正在加载图片…</div>}
      {src && <img className="file-image-preview" src={src} alt={name}
        onLoad={e => setSize(e.currentTarget.naturalWidth + " × " + e.currentTarget.naturalHeight)}
        onError={() => setError("图片数据不完整或浏览器不支持此格式。")}
        style={{ visibility: size ? "visible" : "hidden", ...(zoom ? { width: zoom + "%", maxHeight: "none", maxWidth: "none" } : {}) }}/>}
    </div>
    <div className="preview-controls">
      <span className="mono muted">{size}</span>
      <button type="button" className="btn btn-sm" onClick={() => setZoom(0)}>适应窗口</button>
      <button type="button" className="btn btn-sm" aria-label="缩小图片" onClick={() => setZoom(v => Math.max(25, (v || 100) - 25))}><Icon name="minus" size={12} /></button>
      <span>{zoom ? zoom + "%" : "自动"}</span>
      <button type="button" className="btn btn-sm" aria-label="放大图片" onClick={() => setZoom(v => Math.min(500, (v || 100) + 25))}><Icon name="plus" size={12} /></button>
    </div>
  </div>;
}
