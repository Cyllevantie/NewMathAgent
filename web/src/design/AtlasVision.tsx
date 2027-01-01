import { useEffect, useId, useRef, type CSSProperties, type ReactNode } from "react";
import { uiKey, useSessionUi } from "../hooks/useSessionUi";

const modes = [
  ["original", "原色"],
  ["gray", "灰度"],
  ["weak", "绿色弱模拟"],
  ["compare", "并排对照"],
] as const;
type VisionMode = (typeof modes)[number][0];

const validVisionMode = (value: unknown): value is VisionMode => modes.some(([id]) => id === value);

export function useAtlasVision() {
  const [mode, setMode] = useSessionUi<VisionMode>(uiKey("atlas", "color-vision"), "original", validVisionMode);
  const filterId = "atlas-vision-" + useId().replace(/[^a-zA-Z0-9_-]/g, "");
  return { mode, setMode, filterId, style: { "--atlas-vision-filter": "url(#" + filterId + ")" } as CSSProperties };
}

export function AtlasVision({ mode, setMode, filterId }: ReturnType<typeof useAtlasVision>) {
  return (
    <div className="vision" role="group" aria-label="图集色彩显示方式">
      <svg width="0" height="0" className="atlas-color-filter" aria-hidden="true">
        <defs><filter id={filterId} colorInterpolationFilters="sRGB">
          <feColorMatrix type="matrix" values=".367 .861 -.228 0 0 .280 .673 .047 0 0 -.012 .043 .969 0 0 0 0 0 1 0" />
        </filter></defs>
      </svg>
      {modes.map(([id, label]) => <button type="button" key={id} aria-pressed={mode === id} onClick={() => setMode(id)}>{label}</button>)}
    </div>
  );
}

export function AtlasSamples({
  compare,
  renderSample,
  children,
}: {
  compare: boolean;
  renderSample?: (variant: "primary" | "compare") => ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="atlas-samples" data-compare={compare}>
      <div className="atlas-sample" aria-label={compare ? "原色" : undefined}>
        {renderSample ? renderSample("primary") : children}
      </div>
      {compare && (
        <div className="atlas-sample atlas-gray-sample" aria-label="灰度">
          {renderSample ? renderSample("compare") : children}
        </div>
      )}
    </div>
  );
}

export function useAtlasTrace(root: React.RefObject<HTMLDivElement>) {
  const currentStage = useRef<Element | null>(null);
  useEffect(() => {
    const container = root.current;
    if (!container) return;
    let timer = 0;
    let highlight: SVGElement | null = null;
    const clear = () => {
      clearTimeout(timer);
      highlight?.remove();
      highlight = null;
      currentStage.current = null;
    };
    const pointerOver = (event: PointerEvent) => {
      if (!(event.target instanceof Element) || matchMedia("(hover: none), (prefers-reduced-motion: reduce)").matches) return;
      const stage = event.target.closest(".atlas-stage");
      if (stage === currentStage.current) return;
      clear();
      if (!stage) return;
      currentStage.current = stage;
      timer = window.setTimeout(() => {
        if (!stage.isConnected) return;
        const lines = stage.querySelectorAll<SVGGeometryElement>(".atlas-sample:first-child svg polyline, .atlas-sample:first-child svg path[stroke]");
        let curve: SVGGeometryElement | undefined;
        let length = 22;
        for (const line of Array.from(lines).slice(0, 35)) {
          if (line.closest("defs") || line.getAttribute("stroke") === "none") continue;
          try {
            const measured = line.getTotalLength();
            if (measured > length) { curve = line; length = measured; }
          } catch { /* A virtualized cell can be hidden during measurement. */ }
        }
        if (!curve) return;
        const trace = curve.cloneNode(false) as SVGElement;
        trace.removeAttribute("id");
        trace.removeAttribute("marker-end");
        trace.style.cssText = "fill:none;stroke:var(--brand);stroke-width:3;stroke-linecap:round;pointer-events:none";
        trace.setAttribute("aria-hidden", "true");
        trace.setAttribute("stroke-dasharray", length * .23 + " " + length);
        curve.after(trace);
        highlight = trace;
        trace.animate([
          { strokeDashoffset: String(length * .23), opacity: 0 },
          { opacity: .86, offset: .21 },
          { opacity: .86, offset: .75 },
          { strokeDashoffset: String(-length), opacity: 0 },
        ], { duration: 780, easing: "ease-out", fill: "both" }).onfinish = () => trace.remove();
      }, 320);
    };
    container.addEventListener("pointerover", pointerOver);
    container.addEventListener("pointerleave", clear);
    container.addEventListener("pointerdown", clear, true);
    container.addEventListener("scroll", clear, true);
    return () => {
      clear();
      container.removeEventListener("pointerover", pointerOver);
      container.removeEventListener("pointerleave", clear);
      container.removeEventListener("pointerdown", clear, true);
      container.removeEventListener("scroll", clear, true);
    };
  }, [root]);
}
