/* Sleek model route selector: pick saved Model Cards, inherit parent route, or type a custom model ID directly inline. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { ModelCardItem } from "../../types/studio";
import { Icon } from "../common/Icon";

interface ModelRouteSelectProps {
  cards: ModelCardItem[];
  cardsGroupLabel?: string;
  selectedCardId: string;
  modelValue: string;
  allowInherit?: boolean;
  inheritLabel?: string;
  isMixed?: boolean;
  mixedLabel?: string;
  placeholder?: string;
  onSelectCard: (card: ModelCardItem) => void;
  onSelectInherit?: () => void;
  onChangeCustomModel: (modelId: string) => void;
}

export function ModelRouteSelect({
  cards,
  cardsGroupLabel = "已保存卡片",
  selectedCardId,
  modelValue,
  allowInherit = true,
  inheritLabel = "沿用主模型",
  isMixed = false,
  mixedLabel = "已分别指定 4 位画手",
  placeholder = "输入自定义模型 ID，例如 claude-opus-4-6",
  onSelectCard,
  onSelectInherit,
  onChangeCustomModel,
}: ModelRouteSelectProps) {
  const [open, setOpen] = useState(false);
  const [inlineEditing, setInlineEditing] = useState(false);
  const [menuStyle, setMenuStyle] = useState<React.CSSProperties>({});
  const wrapRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const matchedCard = selectedCardId ? cards.find((c) => c.id === selectedCardId) || null : null;
  const isCustomActive = !isMixed && !matchedCard && (!allowInherit || inlineEditing || Boolean(modelValue));

  useEffect(() => {
    if (matchedCard || isMixed) {
      setInlineEditing(false);
    }
  }, [matchedCard, isMixed]);

  useLayoutEffect(() => {
    if (!open || !wrapRef.current) return;
    const rect = wrapRef.current.getBoundingClientRect();
    const menuW = Math.max(rect.width, 250);
    const estRows = cards.length + (allowInherit ? 1 : 0) + 2;
    const estH = Math.min(290, estRows * 36 + 34);
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const top = spaceBelow >= estH || spaceBelow >= rect.top ? rect.bottom + 5 : Math.max(12, rect.top - estH - 5);
    const left = Math.min(window.innerWidth - menuW - 12, Math.max(12, rect.left));
    setMenuStyle({ left, top, width: menuW });
  }, [open, cards.length, allowInherit]);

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

  const enterCustomInline = () => {
    setInlineEditing(true);
    setOpen(false);
    if (matchedCard) {
      // Detach from saved card while keeping its model ID as an editable starting point (or empty if desired)
      onChangeCustomModel(matchedCard.modelId);
    }
    window.requestAnimationFrame(() => {
      inputRef.current?.focus();
      inputRef.current?.select();
    });
  };

  return (
    <div className="model-route-select" ref={wrapRef}>
      {isCustomActive ? (
        <div className={`model-route-inline-box${open ? " is-open" : ""}`}>
          <input
            ref={inputRef}
            type="text"
            className="model-route-inline-input mono"
            value={modelValue}
            aria-label={placeholder}
            placeholder={placeholder}
            autoComplete="off"
            onChange={(e) => onChangeCustomModel(e.target.value)}
            onBlur={() => {
              if (!modelValue.trim() && allowInherit) {
                setInlineEditing(false);
              }
            }}
          />
          <button
            type="button"
            className={`model-route-chev-btn${open ? " is-open" : ""}`}
            title="选择已保存卡片或切换模式"
            aria-label="展开模型选择菜单"
            aria-expanded={open}
            onClick={(e) => {
              e.stopPropagation();
              setOpen((v) => !v);
            }}
          >
            <svg viewBox="0 0 16 16" aria-hidden="true">
              <path d="M4 6l4 4 4-4" />
            </svg>
          </button>
        </div>
      ) : (
        <button
          type="button"
          className={`styled-select-trigger model-route-trigger${open ? " is-open" : ""}`}
          aria-haspopup="listbox"
          aria-expanded={open}
          onClick={(e) => {
            e.stopPropagation();
            setOpen((v) => !v);
          }}
        >
          <span className="model-route-label truncate">
            {isMixed ? (
              <span>{mixedLabel}</span>
            ) : matchedCard ? (
              <>
                <span className="model-route-card-name">{matchedCard.name}</span>
                <span className="model-route-card-mid mono">{matchedCard.modelId}</span>
              </>
            ) : allowInherit ? (
              <span className="model-route-inherit-text">{inheritLabel}</span>
            ) : (
              <span className="mono">{modelValue || "未配置模型"}</span>
            )}
          </span>
          <svg className="styled-select-chev" viewBox="0 0 16 16" aria-hidden="true">
            <path d="M4 6l4 4 4-4" />
          </svg>
        </button>
      )}

      {open &&
        createPortal(
          <div
            ref={menuRef}
            className="model-combo-menu styled-select-menu model-route-menu"
            role="listbox"
            aria-label="选择模型卡片或自定义模型"
            style={menuStyle}
            onMouseDown={(e) => e.stopPropagation()}
          >
            {cards.length > 0 && (
              <>
                <div className="model-combo-head">{cardsGroupLabel}</div>
                {cards.map((card) => {
                  const isSel = matchedCard?.id === card.id;
                  return (
                    <button
                      key={card.id}
                      type="button"
                      role="option"
                      aria-selected={isSel}
                      className={`styled-select-opt model-route-opt${isSel ? " is-selected" : ""}`}
                      onClick={() => {
                        setInlineEditing(false);
                        onSelectCard(card);
                        setOpen(false);
                      }}
                    >
                      <span className="styled-select-opt-main">
                        <span className="truncate">{card.name}</span>
                        <span className="styled-select-opt-sub mono truncate">{card.modelId}</span>
                      </span>
                      {isSel && <span className="styled-select-check"><Icon name="check" size={12} /> </span>}
                    </button>
                  );
                })}
              </>
            )}

            <div className="model-combo-head">{allowInherit ? "默认与自定义" : "自定义"}</div>
            {allowInherit && onSelectInherit && (
              <button
                type="button"
                role="option"
                aria-selected={!matchedCard && !isCustomActive && !isMixed}
                className={`styled-select-opt${!matchedCard && !isCustomActive && !isMixed ? " is-selected" : ""}`}
                onClick={() => {
                  setInlineEditing(false);
                  onSelectInherit();
                  setOpen(false);
                }}
              >
                <span className="truncate">{inheritLabel}</span>
                {!matchedCard && !isCustomActive && !isMixed && <span className="styled-select-check"><Icon name="check" size={12} /> </span>}
              </button>
            )}
            <button
              type="button"
              role="option"
              aria-selected={isCustomActive}
              className={`styled-select-opt model-route-custom-opt${isCustomActive ? " is-selected" : ""}`}
              onClick={enterCustomInline}
            >
              <span className="styled-select-opt-main">
                <span><Icon name="pencil" size={12} /> 自定义模型</span>
                <span className="styled-select-opt-sub">直接在框内手填模型 ID</span>
              </span>
              {isCustomActive && <span className="styled-select-check"><Icon name="check" size={12} /> </span>}
            </button>
          </div>,
          document.body,
        )}
    </div>
  );
}
