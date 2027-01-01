/* Six-theme staggered-reveal popover anchored above the sidebar footer theme button. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { THEMES } from "../../data/constants";
import { Icon } from "../common/Icon";
import { useStudio } from "../../state/StudioContext";

interface ThemePopoverProps {
  anchorEl: HTMLElement | null;
  onClose: () => void;
}

export function ThemePopover({ anchorEl, onClose }: ThemePopoverProps) {
  const { theme, setTheme } = useStudio();
  const popRef = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number }>({ left: 12, top: 12 });

  useLayoutEffect(() => {
    if (!anchorEl) return;
    const rect = anchorEl.getBoundingClientRect();
    const popW = popRef.current?.offsetWidth || 286;
    const popH = popRef.current?.offsetHeight || 240;
    setPos({
      left: Math.min(window.innerWidth - popW - 12, Math.max(12, rect.left - 80)),
      top: Math.max(14, rect.top - popH - 10),
    });
  }, [anchorEl]);

  useEffect(() => {
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node;
      if (popRef.current?.contains(t) || anchorEl?.contains(t)) return;
      onClose();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [anchorEl, onClose]);

  return (
    <div
      ref={popRef}
      className="popover theme-popover-menu"
      role="dialog"
      aria-label="切换主题"
      style={{ left: pos.left, top: pos.top }}
    >
      <div className="theme-pop-header">
        <span>界面主题</span>
      </div>
      <div className={`theme-grid${THEMES.length > 6 ? " is-many" : ""}`}>
        {THEMES.map((th, idx) => (
          <button
            key={th.id}
            type="button"
            className={`theme-option-card${theme === th.id ? " active" : ""}`}
            style={{ animationDelay: `${idx * 30}ms` }}
            onClick={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const x = e.clientX || Math.round(rect.left + rect.width / 2);
              const y = e.clientY || Math.round(rect.top + rect.height / 2);
              // Hide the popover synchronously BEFORE startViewTransition captures the old snapshot so
              // there is no half-closed menu frozen inside the old-theme layer or abrupt disappearance.
              if (popRef.current) popRef.current.style.display = "none";
              onClose();
              setTheme(th.id, { x, y });
            }}
          >
            <div className="theme-swatch-bar" style={{ background: th.bg }}>
              <span className="theme-swatch-chip" style={{ background: th.surface }} />
              <span className="theme-swatch-chip" style={{ background: th.dot }} />
              <span style={{ marginLeft: "auto", fontSize: 10, fontWeight: 700, color: th.dot }}>
                {theme === th.id ? <Icon name="check" size={11} /> : null}
              </span>
            </div>
            <div className="theme-option-meta">
              <span>{th.label}</span>
              <span className="theme-option-tag">{th.tag}</span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
