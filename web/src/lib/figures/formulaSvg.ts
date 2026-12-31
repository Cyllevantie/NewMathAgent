import { liteAdaptor } from "mathjax-full/js/adaptors/liteAdaptor.js";
import { RegisterHTMLHandler } from "mathjax-full/js/handlers/html.js";
import { TeX } from "mathjax-full/js/input/tex.js";
import "mathjax-full/js/input/tex/ams/AmsConfiguration.js";
import "mathjax-full/js/input/tex/newcommand/NewcommandConfiguration.js";
import { mathjax } from "mathjax-full/js/mathjax.js";
import { SVG } from "mathjax-full/js/output/svg.js";

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);

// Inline the glyph outlines so standalone SVG and raster exports use identical math.
const document = mathjax.document("", {
  InputJax: new TeX({ packages: ["base", "ams", "newcommand"] }),
  OutputJax: new SVG({ fontCache: "none" }),
});

export function renderFormulaSvg(formula: string): string {
  const rendered = document.convert(formula, { display: false });
  const [root] = adaptor.tags(rendered, "svg");
  return root ? adaptor.outerHTML(root) : "";
}
