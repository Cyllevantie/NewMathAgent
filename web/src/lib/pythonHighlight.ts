/* Lightweight linear-time Python lexer for file previews (no external highlight dependency). */

export type PyTokenType =
  | "text"
  | "kw"
  | "builtin"
  | "str"
  | "num"
  | "comment"
  | "func"
  | "cls"
  | "decorator";

export interface PyToken {
  type: PyTokenType;
  value: string;
}

const KEYWORDS = [
  "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class", "continue",
  "def", "del", "elif", "else", "except", "finally", "for", "from", "global", "if", "import", "in",
  "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
  "match", "case",
];

const BUILTINS = [
  "abs", "aiter", "all", "anext", "any", "ascii", "bin", "bool", "breakpoint", "bytearray", "bytes",
  "callable", "chr", "classmethod", "compile", "complex", "delattr", "dict", "dir", "divmod",
  "enumerate", "eval", "exec", "filter", "float", "format", "frozenset", "getattr", "globals",
  "hasattr", "hash", "help", "hex", "id", "input", "int", "isinstance", "issubclass", "iter", "len",
  "list", "locals", "map", "max", "memoryview", "min", "next", "object", "oct", "open", "ord", "pow",
  "print", "property", "range", "repr", "reversed", "round", "set", "setattr", "slice", "sorted",
  "staticmethod", "str", "sum", "super", "tuple", "type", "vars", "zip",
  "self", "cls", "__file__", "__name__", "__doc__", "__all__", "__import__",
];

// Sticky + global: every branch is anchored at lastIndex. `other` guarantees >=1 char consumed per step.
const TOKEN_RE = new RegExp(
  [
    "(?<comment>#[^\\r\\n]*)",
    "(?<str>(?:[rRuUbB]|[fF]|[bB][rR]|[rR][bB]|[fF][rR]|[rR][fF])?(?:\"\"\"[\\s\\S]*?(?:\"\"\"|$)|'''[\\s\\S]*?(?:'''|$)|\"(?:\\\\[\\s\\S]|[^\\\\\"\\r\\n])*(?:\"|$)|'(?:\\\\[\\s\\S]|[^\\\\'\\r\\n])*(?:'|$)))",
    "(?<decorator>@[A-Za-z_]\\w*(?:\\.[A-Za-z_]\\w*)*)",
    `(?<kw>\\b(?:${KEYWORDS.join("|")})\\b)`,
    `(?<builtin>\\b(?:${BUILTINS.join("|")})\\b)`,
    "(?<num>(?:\\b0[xX][0-9a-fA-F_]+\\b|\\b0[bB][01_]+\\b|\\b0[oO][0-7_]+\\b|\\b\\d[\\d_]*\\.?[\\d_]*(?:[eE][+-]?\\d+)?j|\\b\\d[\\d_]*\\.[\\d_]*(?:[eE][+-]?\\d+)?|\\B\\.\\d[\\d_]*(?:[eE][+-]?\\d+)?|\\b\\d[\\d_]*(?:[eE][+-]?\\d+)?))",
    "(?<ident>[A-Za-z_\\u0080-\\uFFFF][A-Za-z0-9_\\u0080-\\uFFFF]*)",
    "(?<op>\\*\\*=|//=|>>=|<<=|:=|==|!=|<=|>=|\\*\\*|//|>>|<<|->|\\+=|-=|\\*=|/=|%=|@=|&=|\\|=|\\^=|[+\\-*/%@&|^~<>=]|\\(|\\)|\\[|\\]|\\{|\\}|,|;|:|\\.)",
    "(?<ws>[ \\t\\r\\n]+)",
    "(?<other>[\\s\\S])",
  ].join("|"),
  "gy",
);

function isLineStartOnlyWhitespace(code: string, index: number): boolean {
  let i = index - 1;
  while (i >= 0 && code[i] !== "\n") {
    if (code[i] !== " " && code[i] !== "\t") return false;
    i -= 1;
  }
  return true;
}

/** Tokenize a full Python source string in O(n) time. Concatenating token values equals the input. */
export function tokenizePython(code: string): PyToken[] {
  const tokens: PyToken[] = [];
  if (!code) return tokens;
  let pos = 0;
  let lastMeaningful: PyToken | null = null;

  while (pos < code.length) {
    TOKEN_RE.lastIndex = pos;
    const m = TOKEN_RE.exec(code);
    if (!m || m.index !== pos) {
      tokens.push({ type: "text", value: code[pos] });
      pos += 1;
      lastMeaningful = tokens[tokens.length - 1];
      continue;
    }
    const groups = m.groups || {};
    const value = m[0] || code[pos];
    pos += value.length || 1;

    let type: PyTokenType = "text";
    if (groups.comment !== undefined) type = "comment";
    else if (groups.str !== undefined) type = "str";
    else if (groups.decorator !== undefined && isLineStartOnlyWhitespace(code, m.index)) type = "decorator";
    else if (groups.kw !== undefined) type = "kw";
    else if (groups.builtin !== undefined) type = "builtin";
    else if (groups.num !== undefined) type = "num";
    else if (groups.ident !== undefined) {
      if (lastMeaningful && lastMeaningful.type === "kw" && lastMeaningful.value === "def") type = "func";
      else if (lastMeaningful && lastMeaningful.type === "kw" && lastMeaningful.value === "class") type = "cls";
    }

    const tok: PyToken = { type, value };
    tokens.push(tok);
    if (type !== "text") lastMeaningful = tok;
  }
  return tokens;
}

/** Tokenize and split into display lines (handles multi-line triple-quoted strings cleanly). */
export function pythonToLines(code: string): PyToken[][] {
  const lines: PyToken[][] = [[]];
  for (const tok of tokenizePython(code)) {
    const parts = tok.value.split("\n");
    for (let i = 0; i < parts.length; i += 1) {
      if (i > 0) lines.push([]);
      if (parts[i]) lines[lines.length - 1].push({ type: tok.type, value: parts[i] });
    }
  }
  return lines;
}

export function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Render highlighted lines to HTML for one <pre><code> block; line separators are real \n characters. */
export function pythonLinesToHtml(lines: PyToken[][]): string {
  return lines
    .map((line) =>
      line
        .map((t) => (t.type === "text" ? escapeHtml(t.value) : `<span class="py-tok-${t.type}">${escapeHtml(t.value)}</span>`))
        .join(""),
    )
    .join("\n");
}
