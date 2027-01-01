import { useEffect, useRef } from "react";
import { useMediaQuery } from "../hooks/useMediaQuery";

/** A travelling wave with a slower, counter-rotating twist across the ribbon. */
export function StudioWave() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    let strokeColor = getComputedStyle(canvas).color;
    const refreshColor = () => {
      strokeColor = getComputedStyle(canvas).color;
    };
    const themeObserver = typeof MutationObserver !== "undefined"
      ? new MutationObserver(refreshColor)
      : null;
    themeObserver?.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme", "class", "style"],
    });
    const steps = 144;
    const envelope = new Float32Array(steps + 1);
    const baseline = new Float32Array(steps + 1);
    let elapsed = 0;
    let lastFrame = 0;
    let frame = 0;
    let pointerX = 0.5;
    let targetX = 0.5;
    let bend = 0;
    let targetBend = 0;
    const move = (event: PointerEvent) => {
      if (!canvas.clientWidth || !canvas.clientHeight) return;
      targetX = event.offsetX / canvas.clientWidth;
      targetBend = (event.offsetY / canvas.clientHeight - 0.5) * 0.16;
    };
    const release = () => { targetBend = 0; };

    const draw = (now: number) => {
      const dt = Math.min(0.05, Math.max(0, (now - lastFrame) / 1000));
      lastFrame = now;
      elapsed += dt;
      const follow = 1 - Math.exp(-dt * 8);
      pointerX += (targetX - pointerX) * follow;
      bend += (targetBend - bend) * follow;

      const { width, height } = canvas;
      ctx.clearRect(0, 0, width, height);
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = height * 0.009;
      ctx.globalAlpha = 0.44;

      const spread = 1.08 + 0.17 * Math.sin(elapsed * 0.72);
      const midpoint = 0.5 + 0.055 * Math.sin(elapsed * 0.53);
      for (let j = 0; j <= steps; j++) {
        const x = j / steps;
        envelope[j] = 0.08 + 0.24 * Math.exp(-22 * (x - midpoint) ** 2);
        baseline[j] = 0.5 + bend * Math.exp(-44 * (x - pointerX) ** 2);
      }
      const strands = Math.min(26, Math.max(10, Math.round(height / 7)));
      for (let i = 0; i < strands; i++) {
        const strand = 2 * i / (strands - 1) - 1;
        ctx.beginPath();
        for (let j = 0; j <= steps; j++) {
          const x = j / steps;
          const center = x - 0.5;
          const wave = envelope[j] * Math.sin(14 * center - elapsed + strand * spread + 0.4);
          const twist = 0.078 * Math.sin(9 * center - elapsed * 0.62 - strand * 1.1);
          ctx.lineTo(x * width, (baseline[j] + wave + twist) * height);
        }
        ctx.stroke();
      }
      frame = requestAnimationFrame(draw);
    };

    const size = new ResizeObserver(() => {
      // Supersample fine lines on standard displays to avoid shimmering.
      const scale = Math.min(3, Math.max(2, window.devicePixelRatio));
      canvas.width = Math.round(canvas.clientWidth * scale);
      canvas.height = Math.round(canvas.clientHeight * scale);
    });
    const visibility = new IntersectionObserver(([entry]) => {
      cancelAnimationFrame(frame);
      if (entry.isIntersecting) {
        refreshColor();
        lastFrame = performance.now();
        frame = requestAnimationFrame(draw);
      }
    });
    size.observe(canvas);
    visibility.observe(canvas);
    canvas.addEventListener("pointermove", move);
    canvas.addEventListener("pointerleave", release);
    canvas.addEventListener("pointercancel", release);
    return () => {
      themeObserver?.disconnect();
      size.disconnect();
      visibility.disconnect();
      cancelAnimationFrame(frame);
      canvas.removeEventListener("pointermove", move);
      canvas.removeEventListener("pointerleave", release);
      canvas.removeEventListener("pointercancel", release);
    };
  }, [reduced]);

  if (reduced) return <img src="/assets/studio/signal.svg" className="signal" alt="" />;
  return <canvas ref={canvasRef} className="signal" aria-hidden="true" />;
}
