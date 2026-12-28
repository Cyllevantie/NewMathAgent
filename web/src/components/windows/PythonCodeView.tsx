/* Syntax-highlighted Python code block with a sticky line-number gutter and clean copy output. */

import { memo, useMemo } from "react";
import { pythonLinesToHtml, pythonToLines } from "../../lib/pythonHighlight";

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
      <div className="py-code-gutter mono" aria-hidden="true">{gutter}</div>
      <pre className="py-code-pre mono">
        <code dangerouslySetInnerHTML={{ __html: html }} />
      </pre>
    </div>
  );
});
