/* Split text input and independent dropdown button combobox supporting custom model IDs and fetched model lists. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { BASE_MODEL_LIST } from "../../data/constants";
import { Icon } from "./Icon";

interface ModelComboBoxProps {
  id?: string;
  value: string;
  onChange: (nextVal: string) => void;
  fetchedModels: string[];
  placeholder?: string;
  allowInherit?: boolean;
  inheritLabel?: string;
  ariaLabel?: string;
}

export function ModelComboBox({
  id,
  value,
  onChange,
  fetchedModels,
  placeholder = "输入或选择模型 ID",
  allowInherit = false,
  inheritLabel = "（沿用主模型）",
  ariaLabel,
}: ModelComboBoxProps) {
  const [open, setOpen] = useState(false);
  const [menuStyle, setMenuStyle] = useState<React.CSSProperties>({});
  const wrapRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const hasFetched = fetchedModels.length > 0;
  const models = hasFetched ? fetchedModels : BASE_MODEL_LIST;

  useLayoutEffect(() => {
    if (!open || !wrapRef.current) return;
    const rect = wrapRef.current.getBoundingClientRect();
    const menuW = Math.max(rect.width, 210);
    const estH = Math.min(250, (models.length + (allowInherit ? 2 : 1)) * 32 + 20);
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const top = spaceBelow >= estH || spaceBelow >= rect.top ? rect.bottom + 5 : Math.max(12, rect.top - estH - 5);
    const left = Math.min(window.innerWidth - menuW - 12, Math.max(12, rect.left));
    setMenuStyle({ left, top, width: menuW });
  }, [open, models.length, allowInherit]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      const target = e.target as Node;
      if (wrapRef.current?.contains(target) || menuRef.current?.contains(target)) return;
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

  const trimmed = value.trim();

  return (
    <div className="model-combo" ref={wrapRef}>
      <input
        type="text"
        id={id}
        className="input mono model-combo-input"
        value={value}
        aria-label={ariaLabel || "模型 ID"}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" && !open) { e.preventDefault(); setOpen(true); }
          else if (e.key === "Escape" && open) { e.preventDefault(); e.stopPropagation(); setOpen(false); }
        }}
        placeholder={placeholder}
        autoComplete="off"
      />
      <button
        type="button"
        className={`model-combo-toggle${open ? " is-open" : ""}`}
        title="选择预设或已获取的模型"
        aria-label={ariaLabel ? `${ariaLabel}列表` : "展开模型列表"}
        aria-expanded={open}
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
      >
        <svg viewBox="0 0 16 16">
          <path d="M4 6l4 4 4-4" />
        </svg>
      </button>

      {open &&
        createPortal(
          <div
            ref={menuRef}
            className="model-combo-menu"
            role="listbox"
            aria-label="模型列表"
            style={menuStyle}
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div className="model-combo-head">
              {hasFetched ? `接口可用模型 (${models.length})` : "常用预设（点击「获取模型列表」从接口检测）"}
            </div>
            {allowInherit && (
              <button
                type="button"
                role="option"
                aria-selected={trimmed === ""}
                className={`model-combo-opt is-inherit${trimmed === "" ? " is-selected" : ""}`}
                onClick={() => {
                  onChange("");
                  setOpen(false);
                }}
              >
                <span className="truncate">{inheritLabel}</span>
                {trimmed === "" && <span><Icon name="check" size={12} /> </span>}
              </button>
            )}
            {models.map((m) => {
              const sel = trimmed === m;
              return (
                <button
                  key={m}
                  type="button"
                  role="option"
                  aria-selected={sel}
                  className={`model-combo-opt${sel ? " is-selected" : ""}`}
                  onClick={() => {
                    onChange(m);
                    setOpen(false);
                  }}
                >
                  <span className="truncate">{m}</span>
                  {sel && <span><Icon name="check" size={12} /> </span>}
                </button>
              );
            })}
          </div>,
          document.body,
        )}
    </div>
  );
}
