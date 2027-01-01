import type { FileItem } from "../types/studio";

type PaperFile = Pick<FileItem, "artifactPath" | "name" | "kind">;
const pdfPath = (file: PaperFile) => file.artifactPath || file.name;
const isAppendix = (name: string) => /(?:^|[/_\s.-])(?:appendix|supplement)(?:[/_\s.-]|$)|附录|支撑材料/i.test(name);

/** Prefer the published body over appendices or internal drafts. */
export function findFinalPaper<T extends PaperFile>(files: T[]): T | undefined {
  const pdfs = files.filter((file) => /\.pdf$/i.test(pdfPath(file)));
  const published = pdfs.filter((file) => /(^|\/)产物\/论文\//.test(pdfPath(file)));
  return published.find((file) => !isAppendix(pdfPath(file))) ??
    pdfs.find((file) => file.kind === "论文" && !isAppendix(pdfPath(file))) ??
    published[0] ?? pdfs.find((file) => file.kind === "论文");
}

/** The portfolio can show a compiled draft even before U5 publishes the paper. */
export function paperCoverSources<T extends PaperFile>(files: T[]): T[] {
  const body = findFinalPaper(files.filter((file) => !isAppendix(pdfPath(file))));
  const draft = files.find((file) => /^work\/paper\/main\.pdf$/i.test(pdfPath(file)));
  if (!body || body === draft) return draft ? [draft] : [];
  return draft ? [body, draft] : [body];
}
