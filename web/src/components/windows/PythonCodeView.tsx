/* Syntax-highlighted Python code block with a sticky line-number gutter and copy button. */

import { memo, useMemo, useState } from "react";
import { pythonLinesToHtml, pythonToLines } from "../../lib/pythonHighlight";
import { Icon } from "../common/Icon";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className={`polish-copy-btn${copied ? " is-copied" : ""}`}
      onClick={() => {
        navigator.clipboard?.writeText(text).then(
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
  );
}

export const PythonCodeView = memo(function PythonCodeView({ text }: { text: string }) {
  const { html, gutter } = useMemo(() => {
    const lines = pythonToLines(text);
    return {
      html: pythonLinesToHtml(lines),
      gutter: lines.map((_, i) => String(i + 1)).join("\n"),
    };
  }, [text]);

  return (
    <div className="py-code-card">
      <div className="polish-code-head">
        <span className="polish-code-lang">python</span>
        <CopyButton text={text} />
      </div>
      <div className="py-code-body">
        <div className="py-code-gutter mono" aria-hidden="true">{gutter}</div>
        <pre className="py-code-pre mono">
          <code dangerouslySetInnerHTML={{ __html: html }} />
        </pre>
      </div>
    </div>
  );
});
