/* Sleek portal-based custom dropdown replacing ugly native OS <select> menus across Settings. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Icon } from "./Icon";

export interface StyledSelectOption {
  value: string;
  label: string;
  sub?: string;
}

interface StyledSelectProps {
  value: string;
  options: StyledSelectOption[];
  onChange: (nextVal: string) => void;
  placeholder?: string;
  title?: string;
  ariaLabel?: string;
  style?: React.CSSProperties;
  className?: string;
  mono?: boolean;
}

export function StyledSelect({
  value,
  options,
  onChange,
  placeholder = "请选择",
  title,
  ariaLabel,
  style,
  className = "",
  mono = false,
}: StyledSelectProps) {
  const [open, setOpen] = useState(false);
  const [menuStyle, setMenuStyle] = useState<React.CSSProperties>({});
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const selected = options.find((o) => o.value === value);

  useLayoutEffect(() => {
    if (!open || !triggerRef.current) return;
    const rect = triggerRef.current.getBoundingClientRect();
    const menuW = Math.max(rect.width, 168);
    const estH = Math.min(260, options.length * 34 + 14);
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const top = spaceBelow >= estH || spaceBelow >= rect.top ? rect.bottom + 5 : Math.max(12, rect.top - estH - 5);
    const left = Math.min(window.innerWidth - menuW - 12, Math.max(12, rect.left));
    setMenuStyle({ left, top, width: menuW });
  }, [open, options.length]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      const target = e.target as Node;
      if (triggerRef.current?.contains(target) || menuRef.current?.contains(target)) return;
      setOpen(false);
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        setOpen(false);
      }
    };
    const onClose = () => setOpen(false);
    const onScroll = (e: Event) => {
      if (e.target instanceof Node && menuRef.current?.contains(e.target)) return;
      setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    window.addEventListener("keydown", onKeyDown, true);
    window.addEventListener("resize", onClose);
    window.addEventListener("scroll", onScroll, true);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      window.removeEventListener("keydown", onKeyDown, true);
      window.removeEventListener("resize", onClose);
      window.removeEventListener("scroll", onScroll, true);
    };
  }, [open]);

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className={`styled-select-trigger${open ? " is-open" : ""}${mono ? " mono" : ""}${className ? ` ${className}` : ""}`}
        style={style}
        title={title || selected?.label}
        aria-label={ariaLabel || title}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
      >
        <span className="truncate">{selected?.label || placeholder}</span>
        <svg className="styled-select-chev" viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 6l4 4 4-4" />
        </svg>
      </button>

      {open &&
        createPortal(
          <div
            ref={menuRef}
            className="model-combo-menu styled-select-menu"
            role="listbox"
            aria-label={ariaLabel || title || "选项列表"}
            style={menuStyle}
            onMouseDown={(e) => e.stopPropagation()}
          >
            {options.map((opt) => {
              const isSel = opt.value === value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  role="option"
                  aria-selected={isSel}
                  className={`styled-select-opt${isSel ? " is-selected" : ""}${mono ? " mono" : ""}`}
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                  }}
                >
                  <span className="styled-select-opt-main">
                    <span className="truncate">{opt.label}</span>
                    {opt.sub && <span className="styled-select-opt-sub truncate">{opt.sub}</span>}
                  </span>
                  {isSel && <span className="styled-select-check"><Icon name="check" size={12} /> </span>}
                </button>
              );
            })}
          </div>,
          document.body,
        )}
    </>
  );
}
