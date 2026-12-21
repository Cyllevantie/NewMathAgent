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
import "./styles/theme-overrides.css";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
