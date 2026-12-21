/* Pure React renderer for academic modeling vector diagrams with optional raster preview support. */

import { useEffect, useId, useState } from "react";
import { findAtlasTemplate } from "../../data/atlasCatalog";
import { PALETTES } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { PaletteId } from "../../types/studio";

interface DiagramSvgProps {
  tplId?: string;
  paletteId?: PaletteId;
  compact?: boolean;
  fitContain?: boolean;
  previewUrl?: string;
  alt?: string;
}

export function DiagramSvg({
  tplId,
  paletteId = "blue",
  compact = false,
  fitContain = false,
  previewUrl,
  alt,
}: DiagramSvgProps) {
  const { atlasTemplates } = useStudio();
  const [imgFailed, setImgFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  const rawUid = useId().replace(/[^a-zA-Z0-9_-]/g, "");

  useEffect(() => {
    setImgFailed(false);
  }, [previewUrl]);

  if (previewUrl && imgFailed) {
    return (
      <div className="file-viewer-error" role="alert">
        <span>配图暂时无法预览，请检查源文件。</span>
        <button type="button" className="btn btn-sm" onPointerDown={e => e.stopPropagation()} onClick={e => {
          e.stopPropagation();
          setRetry(n => n + 1);
          setImgFailed(false);
        }}>重新加载</button>
      </div>
    );
  }
  if (previewUrl) {
    return (
      <img
        src={retry && previewUrl.startsWith("/api/")
          ? previewUrl + (previewUrl.includes("?") ? "&" : "?") + "retry=" + retry : previewUrl}
        alt={alt || tplId || "figure"}
        onError={() => setImgFailed(true)}
        style={
          fitContain
            ? {
                display: "block",
                maxWidth: "100%",
                maxHeight: "100%",
                width: "auto",
                height: "auto",
                objectFit: "contain",
                background: "#ffffff",
                pointerEvents: "none",
              }
            : {
                display: "block",
                width: "100%",
                background: "#ffffff",
                borderRadius: 7,
                border: "1px solid var(--border)",
                pointerEvents: "none",
              }
        }
      />
    );
  }

  const pal = PALETTES[paletteId] || PALETTES.blue;
  const tpl = findAtlasTemplate(atlasTemplates, tplId);
  const nodes = tpl.nodes?.length ? tpl.nodes : ["输入", "模型", "求解", "验证", "输出"];
  const boxW = 130;
  const gap = 22;
  const startX = 24;
  const totalW = startX * 2 + nodes.length * boxW + (nodes.length - 1) * gap;
  const markId = `arrow_${rawUid}`;

  return (
    <svg
      viewBox={`0 0 ${totalW} 200`}
      width={fitContain ? undefined : "100%"}
      style={
        fitContain
          ? {
              display: "block",
              maxWidth: "100%",
              maxHeight: "100%",
              width: "auto",
              height: "auto",
              background: "#ffffff",
              pointerEvents: "none",
            }
          : {
              display: "block",
              background: "#ffffff",
              borderRadius: 7,
              border: "1px solid var(--border)",
              pointerEvents: "none",
            }
      }
    >
      <defs>
        <marker
          id={markId}
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="6"
          markerHeight="6"
          orient="auto-start-reverse"
        >
          <path d="M 0 1 L 10 5 L 0 9 z" fill={pal.accent} />
        </marker>
      </defs>
      <rect x="0" y="0" width={totalW} height="40" fill={pal.soft} />
      <text x="18" y="25" fontSize={compact ? 15 : 13} fontWeight={700} fill={pal.main}>
        {tpl.title}
      </text>
      {!compact && (
        <text x={totalW - 18} y="25" textAnchor="end" fontSize="11" fill={pal.sub}>
          {tpl.section} · {pal.label}
        </text>
      )}
      {nodes.map((label, i) => {
        const x = startX + i * (boxW + gap);
        const y = 74;
        const isCore = i === 1 || i === 2;
        const fill = isCore ? pal.main : pal.soft;
        const textFill = isCore ? "#ffffff" : pal.main;
        const stroke = isCore ? pal.main : pal.accent;
        return (
          <g key={`${i}-${label}`}>
            <rect x={x} y={y} width={boxW} height={66} rx={8} fill={fill} stroke={stroke} strokeWidth={1.6} />
            <text
              x={x + 11}
              y={y + 21}
              fontSize="10"
              fontWeight={700}
              fill={isCore ? "rgba(255,255,255,0.78)" : pal.sub}
            >
              STEP 0{i + 1}
            </text>
            <text x={x + 11} y={y + 42} fontSize="11.5" fontWeight={700} fill={textFill}>
              {label.slice(0, 8)}
            </text>
            <text
              x={x + 11}
              y={y + 56}
              fontSize="9.5"
              fill={isCore ? "rgba(255,255,255,0.86)" : pal.sub}
            >
              {label.slice(8, 17)}
            </text>
            {i < nodes.length - 1 && (
              <line
                x1={x + boxW + 2}
                y1={y + 33}
                x2={x + boxW + gap - 4}
                y2={y + 33}
                stroke={pal.accent}
                strokeWidth={2}
                markerEnd={`url(#${markId})`}
              />
            )}
          </g>
        );
      })}
      <path
        d={`M ${startX + boxW * 3 + gap * 2.5} 148 C ${startX + boxW * 3 + gap * 2.5} 176, ${startX + boxW * 1.5 + gap} 176, ${startX + boxW * 1.5 + gap} 146`}
        fill="none"
        stroke={pal.sub}
        strokeWidth={1.4}
        strokeDasharray="5 4"
        markerEnd={`url(#${markId})`}
      />
      <text x={totalW / 2} y="189" textAnchor="middle" fontSize="10.5" fill={pal.sub}>
        闭环反馈校验 · 跨阶段参数联动
      </text>
    </svg>
  );
}
