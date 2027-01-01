/* Application entry point mounting MathAgent Studio and ordered theme stylesheets. */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "katex/dist/katex.min.css";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/layout.css";
import "./styles/overlays.css";
import "./styles/preview.css";
import "./styles/figures.css";
import "./styles/latex-showcase.css";
import "./styles/theme-overrides.css";
import "./styles/polish.css";
import "./styles/settings.css";
import "./design/design.css";
import "./design/surfaces.css";
import "./design/motion.css";
import App from "./App";

function reloadOnceAfterChunkFailure(): void {
  const now = Date.now();
  let last = 0;
  try {
    last = Number(sessionStorage.getItem("nma_chunk_reload_at") || 0);
  } catch {
    /* storage unavailable */
  }
  if (now - last < 15000) return;
  try {
    sessionStorage.setItem("nma_chunk_reload_at", String(now));
  } catch {
    /* storage unavailable */
  }
  window.location.reload();
}

/* A long-lived tab may reference lazy chunks removed by a newer frontend build; reload once
   with the fresh index.html instead of leaving the app broken on the next click. */
window.addEventListener("vite:preloadError", (event) => {
  event.preventDefault();
  reloadOnceAfterChunkFailure();
});
window.addEventListener("unhandledrejection", (event) => {
  const reason = event.reason as { message?: string } | string | undefined;
  const message = typeof reason === "string" ? reason : String(reason?.message || "");
  if (/dynamically imported module|Importing a module script failed|Loading chunk/i.test(message)) {
    reloadOnceAfterChunkFailure();
  }
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
