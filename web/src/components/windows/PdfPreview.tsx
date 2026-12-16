import { useEffect, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/TextLayer.css";

pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();

export default function PdfPreview({ url, title }: { url: string; title: string }) {
  const host = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [page, setPage] = useState(1);
  const [count, setCount] = useState(0);
  const [native, setNative] = useState(false);
  useEffect(() => {
    const el = host.current;
    if (!el) return;
    const observer = new ResizeObserver(() => setWidth(Math.max(160, el.clientWidth - 20)));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  const go = (next: number) => {
    setPage(Math.min(count, Math.max(1, next)));
    host.current?.scrollTo(0, 0);
  };
  return <div className="pdf-reader">
    <div className="preview-controls">
      {!native && <>
        <button className="btn btn-sm" disabled={page <= 1} onClick={() => go(page - 1)}>上一页</button>
        <span>第 {page} / {count || "…"} 页</span>
        <button className="btn btn-sm" disabled={page >= count} onClick={() => go(page + 1)}>下一页</button>
      </>}
      <button className="btn btn-sm" onClick={() => setNative(!native)}>{native ? "文本选择模式" : "浏览器预览"}</button>
    </div>
    <div className="pdf-page-host" ref={host} data-doc-page={page}>
      {native ? <iframe className="file-pdf-frame" title={title} src={url + "#page=" + page} /> :
        <Document file={url} loading="正在读取论文…" onLoadSuccess={({ numPages }) => setCount(numPages)}
          onLoadError={() => setNative(true)} error="无法打开此 PDF，可下载后查看。">
          {width > 0 && <Page width={width} pageNumber={page} renderAnnotationLayer={false}
            renderTextLayer loading="正在绘制页面…" onRenderError={() => setNative(true)} />}
        </Document>}
    </div>
  </div>;
}
