/* Render GFM and LaTeX locally, leaving raw HTML and remote image requests disabled. */
import { memo, useState, type ReactNode } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { Icon } from "../common/Icon";

function mathDelimiters(content: string) {
  return content.replace(/\r+\n?/g, "\n")
    .split(/(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]*`)/g)
    .map((part, index) => index % 2 ? part : part
      .replace(/\\\((.+?)\\\)/g, (_, formula) => "$" + formula.trim() + "$")
      .replace(/\\\[([\s\S]+?)\\\]/g, (_, formula) => "\n$$\n" + formula.trim() + "\n$$\n")
      .replace(/\$\$([^\n$]+)\$\$/g, (_, formula) => "\n$$\n" + formula.trim() + "\n$$\n"))
    .join("");
}


function collectText(node: ReactNode): string {
  if (node == null || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(collectText).join("");
  if (typeof node === "object" && "props" in (node as { props?: unknown })) {
    const props = (node as { props?: { children?: ReactNode } }).props;
    return props && "children" in props ? collectText(props.children) : "";
  }
  return "";
}

function guessLang(node: ReactNode): string {
  try {
    const child: unknown = Array.isArray(node) ? node[0] : node;
    const cls = String((child as { props?: { className?: string } })?.props?.className || "");
    const m = /language-([\w+-]+)/.exec(cls);
    return m ? m[1].toLowerCase() : "code";
  } catch {
    return "code";
  }
}

function CodeBlock({ children }: { children?: ReactNode }) {
  const [copied, setCopied] = useState(false);
  const raw = collectText(children).replace(/\n$/, "");
  const lang = guessLang(children);
  return (
    <pre className="md-code-block">
      <div className="polish-code-head">
        <span className="polish-code-lang">{lang}</span>
        <button
          type="button"
          className={`polish-copy-btn${copied ? " is-copied" : ""}`}
          onClick={() => {
            navigator.clipboard?.writeText(raw).then(
              () => {
                setCopied(true);
                window.setTimeout(() => setCopied(false), 1400);
              },
              () => {},
            );
          }}
        >
          <Icon name={copied ? "check" : "copy"} size={11} />
          {copied ? "已复制" : "复制"}
        </button>
      </div>
      {children}
    </pre>
  );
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
          pre: ({ children }) => <CodeBlock>{children}</CodeBlock>,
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
