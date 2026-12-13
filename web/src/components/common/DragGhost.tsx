/* Pointer-following drag ghost overlay for cards, tabs, nav items, and minimized chips. */

import type { DragGhostState } from "../../hooks/useDragController";
import { DiagramSvg } from "./DiagramSvg";

export function DragGhost({ ghost }: { ghost: DragGhostState }) {
  if (!ghost.visible) return null;

  return (
    <div className="drag-ghost" style={{ left: ghost.x, top: ghost.y }}>
      <div className="drag-ghost-tag">{ghost.tag}</div>
      {ghost.item && (
        <DiagramSvg
          tplId={ghost.item.tplId}
          paletteId={ghost.item.palette}
          previewUrl={ghost.item.previewUrl}
          compact
        />
      )}
    </div>
  );
}
