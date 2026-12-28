/* Render GFM and LaTeX locally, leaving raw HTML and remote image requests disabled. */
import { memo } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";

function mathDelimiters(content: string) {
  return content.replace(/\r+\n?/g, "\n")
    .split(/(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]*`)/g)
    .map((part, index) => index % 2 ? part : part
      .replace(/\\\((.+?)\\\)/g, (_, formula) => "$" + formula.trim() + "$")
      .replace(/\\\[([\s\S]+?)\\\]/g, (_, formula) => "\n$$\n" + formula.trim() + "\n$$\n")
      .replace(/\$\$([^\n$]+)\$\$/g, (_, formula) => "\n$$\n" + formula.trim() + "\n$$\n"))
    .join("");
}

export const MarkdownPreview = memo(function MarkdownPreview({ content, imageUrl, className = "", onFileLink }: {
  content: string;
  imageUrl?: (src: string) => string | undefined;
  className?: string;
  onFileLink?: (path: string) => void;
}) {
  return (
    <div className={`md-preview${className ? ` ${className}` : ""}`}>
      <Markdown skipHtml urlTransform={(url) => url} remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[[rehypeKatex, { trust: false, strict: "ignore", maxExpand: 1000, maxSize: 20 }]]}
        components={{
          table: ({ children }) => <div className="md-table-wrap"><table>{children}</table></div>,
          pre: ({ children }) => <pre className="md-code-block">{children}</pre>,
          a: ({ href, children }) => {
            if (href?.startsWith("nma-file:") && onFileLink) {
              let path = href.slice("nma-file:".length);
              try {
                path = decodeURIComponent(path);
              } catch {
                /* keep raw encoded path */
              }
              return (
                <button type="button" className="msg-file-link" title={`预览 ${path}`} onClick={() => onFileLink(path)}>
                  {children}
                </button>
              );
            }
            return /^https?:\/\//i.test(href || "")
              ? <a href={href} target="_blank" rel="noreferrer">{children}</a> : <span>{children}</span>;
          },
          img: ({ src, alt }) => {
            const url = src && imageUrl?.(src);
            return url ? <img src={url} alt={alt || "文档插图"} loading="lazy" /> : <span>{alt || "插图"}</span>;
          },
        }}>{mathDelimiters(content)}</Markdown>
    </div>
  );
});
