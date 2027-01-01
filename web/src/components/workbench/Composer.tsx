/* Chat composer with provenance quotes, pinned figure chips, stackable image tray, and sub-agent/cache/token controls. */

import { useEffect, useRef, useState } from "react";
import { effortShort, fmtTokens, totalTokens } from "../../lib/format";
import { makeSpring, runSpringJob, stopSpringJob, type SpringJob } from "../../lib/spring";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
import type { ComposerRegion, ComposerSlot } from "../../types/studio";
import { DiagramSvg } from "../common/DiagramSvg";
import { Icon } from "../common/Icon";
import { CachePopover, ChatModelPopover, TokenPopover } from "./ComposerPopovers";

const PURE_QA_RE = /^(?:请)?(?:帮我)?(?:解释|说明|分析|告诉我|说说|讲讲|介绍一下|总结一下|看看|这是什么|什么意思|为什么|怎么理解|数据是多少|数值是多少|有哪些数据)/;
const FIG_EDIT_RE = /(重新生成|重画|重绘|改|换|调整|优化|美化|清爽|简洁|简约|风格|布局|排版|配色|颜色|色板|字体|字号|增大|放大|缩小|突出|删|去|加|增|替换|参考|仿照|做成|画成|变成|虚线|留白|横向|纵向|柱状|折线|热力|散点|棒棒糖|流程图|框架|示意图|结构|标注|图注|标题)/;

function shouldRouteToFigureRegenerate(
  rawText: string,
  slots: ComposerSlot[],
  regions: ComposerRegion[],
  quotesCount: number,
  workFigureIds: Set<string>,
): boolean {
  if (quotesCount > 0) return false;
  const hasWorkFigInSlots = slots.some((sl) => sl.items.some((it) => it.kind === "figure" && workFigureIds.has(it.id)));
  const hasWorkFigInRegions = regions.some((rg) => Boolean(rg.figId && workFigureIds.has(rg.figId)));
  if (!hasWorkFigInSlots && !hasWorkFigInRegions) return false;
  if (hasWorkFigInRegions) return true;
  if (slots.some((sl) => sl.items.some((it) => it.kind === "atlas"))) return true;
  const clean = rawText.trim();
  if (!clean) return true;
  if (FIG_EDIT_RE.test(clean)) return true;
  if (PURE_QA_RE.test(clean)) return false;
  return true;
}

export function Composer() {
  const {
    activeWork,
    openFileViewer,
    composerQuotes,
    removeComposerQuote,
    composerRegions,
    removeComposerRegion,
    focusComposerRegion,
    composerSlots,
    toggleSlotExpanded,
    removeSlot,
    removeSlotItem,
    composerBusy,
    composerStatus,
    sendComposerMessage,
    stopComposerGeneration,
    clearComposerDraft,
    getChatSubagentConfig,
  } = useStudio();
  const figStudio = useFigureStudio();
  const failedRevisions = Object.entries(figStudio.composerRegenFailures)
    .filter(([, revision]) => revision.workId === activeWork.id);

  const { draftText: text, setDraftText: setText } = useStudio();
  const [openPop, setOpenPop] = useState<"model" | "cache" | "token" | null>(null);
  const closePop = () => setOpenPop(null);

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const statusBarRef = useRef<HTMLDivElement>(null);
  const statusJobRef = useRef<SpringJob | null>(null);
  const modelBtnRef = useRef<HTMLButtonElement>(null);
  const cacheBtnRef = useRef<HTMLButtonElement>(null);
  const tokenBtnRef = useRef<HTMLButtonElement>(null);

  const chatCfg = getChatSubagentConfig(activeWork);
  const hasDraft = Boolean(text.trim() || composerQuotes.length || composerRegions.length || composerSlots.length);

  useEffect(() => {
    const bar = statusBarRef.current;
    if (!bar) return;
    const open = Boolean(composerStatus.tone);
    const curH = parseFloat(bar.style.height) || 0;
    stopSpringJob(statusJobRef.current);
    const hS = makeSpring(curH, 380, 30);
    hS.t = open ? 24 : 0;
    statusJobRef.current = runSpringJob({
      springs: [hS],
      onUpdate() {
        const clamped = Math.max(0, hS.x);
        bar.style.height = `${clamped.toFixed(2)}px`;
        bar.style.opacity = Math.max(0, Math.min(1, clamped / 24)).toFixed(3);
      },
    });
    return () => stopSpringJob(statusJobRef.current);
  }, [composerStatus.tone]);

  const handleSend = () => {
    if (composerBusy) return;
    const workFigIds = new Set(activeWork.figures.map((f) => f.id));
    if (
      !activeWork.isDemo &&
      hasDraft &&
      shouldRouteToFigureRegenerate(text, composerSlots, composerRegions, composerQuotes.length, workFigIds)
    ) {
      const snapText = text;
      const snapSlots = composerSlots.map((sl) => ({ ...sl, items: [...sl.items] }));
      const snapRegions = composerRegions.map((rg) => ({ ...rg }));
      clearComposerDraft(new Set(snapRegions.map((rg) => rg.pinId).filter(Boolean)));
      setText("");
      if (textareaRef.current) textareaRef.current.style.height = "42px";
      void figStudio.regenerateFromComposer({
        workId: activeWork.id,
        text: snapText,
        slots: snapSlots,
        regions: snapRegions,
      });
      return;
    }
    if (!hasDraft) return;
    sendComposerMessage(text);
    setText("");
    if (textareaRef.current) textareaRef.current.style.height = "42px";
  };

  let stackCounter = 0;

  return (
    <div className="chat-composer" id="composer-drop-zone">
      {failedRevisions.length > 0 && (
        <div className="composer-retry-list" aria-label="需要重试的配图">
          {failedRevisions.map(([key, failure]) => (
            <div className="composer-retry" key={key}>
              <div className="truncate" role="status" title={failure.error}>
                <strong>{failure.title}</strong> · {failure.pending ? "正在重试…" : failure.error}
              </div>
              <button type="button" className="btn btn-sm" disabled={failure.pending} onClick={() => figStudio.retryComposerRegen(key)}>重试配图</button>
              <button type="button" className="btn btn-ghost btn-sm" disabled={failure.pending} onClick={() => figStudio.dismissComposerRegen(key)} aria-label="移除此重试提示"><Icon name="x" size={12} /></button>
            </div>
          ))}
        </div>
      )}
      {composerQuotes.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
          {composerQuotes.map((q, qIdx) => (
            <div key={`q-${qIdx}`} className="quote-draft">
              <div style={{ minWidth: 0 }}>
                <div className="mono truncate" style={{ fontSize: 10.5, fontWeight: 600 }}>
                  <Icon name="file" size={12} /> {(() => {
                    const source =
                      (q.fileId ? activeWork.files.find((file) => file.id === q.fileId) : undefined) ||
                      activeWork.files.find((file) => file.name === q.sourceFile || file.artifactPath === q.sourceFile);
                    return source ? (
                      <button
                        type="button"
                        className="btn btn-ghost btn-xs"
                        title={q.sourceFile}
                        onClick={() => openFileViewer(source, activeWork)}
                      >
                        {source.stage ? `${source.stage} · ` : ""}{q.sourceFile} ↗
                      </button>
                    ) : (
                      q.sourceFile
                    );
                  })()}
                  {q.loc ? ` · ${q.loc}` : ""}
                </div>
                {q.snippet && q.loc !== "全文" && (
                  <div className="muted truncate" style={{ fontSize: 11 }}>
                    {q.snippet}
                  </div>
                )}
                {q.note && (
                  <div style={{ fontSize: 12, color: "var(--text-primary)", marginTop: 1 }}>{q.note}</div>
                )}
              </div>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                style={{ padding: "0 4px" }}
                onClick={() => removeComposerQuote(qIdx)}
              >
                <Icon name="x" size={12} />
              </button>
            </div>
          ))}
        </div>
      )}

      {composerRegions.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
          {composerRegions.map((rg, rIdx) => (
            <div
              key={rg.pinId || `rg-${rIdx}`}
              className="region-chip"
              title="点击定位到图片中的此框选"
              onClick={() => focusComposerRegion(rIdx)}
            >
              <div style={{ minWidth: 0 }}>
                <div className="region-chip-src truncate">
                  <Icon name="pin" size={12} /> {rg.sourceFile} · {rg.regionLabel}
                </div>
                <div className="region-chip-note">{rg.note}</div>
              </div>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                style={{ padding: "0 4px" }}
                title="移除并同步删除图片上的框选"
                onClick={(e) => {
                  e.stopPropagation();
                  removeComposerRegion(rIdx);
                }}
              >
                <Icon name="x" size={12} />
              </button>
            </div>
          ))}
        </div>
      )}

      {composerSlots.length > 0 && (
        <div className="attach-tray">
          {composerSlots.map((slot, sIdx) => {
            const stacked = slot.items.length > 1;
            if (stacked) {
              stackCounter += 1;
              const stackNo = stackCounter;
              if (slot.expanded) {
                return (
                  <div key={slot.id} className="attach-stack-expanded" data-drop-stack-slot={sIdx}>
                    <div className="attach-stack-head" onClick={() => toggleSlotExpanded(sIdx)}>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                        <strong style={{ color: "var(--brand)" }}>叠放 {stackNo}</strong>
                        <span className="muted">{slot.items.length} 项</span>
                      </span>
                      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                        <button
                          type="button"
                          className="btn btn-sm"
                          style={{ padding: "2px 7px", fontSize: 11 }}
                          title="收起为叠放"
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleSlotExpanded(sIdx);
                          }}
                        >
                          — 缩小
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          style={{ padding: "0 4px" }}
                          title="移除整组"
                          onClick={(e) => {
                            e.stopPropagation();
                            removeSlot(sIdx);
                          }}
                        >
                          <Icon name="x" size={12} />
                        </button>
                      </div>
                    </div>
                    <div className="attach-stack-items">
                      {slot.items.map((it, iIdx) => (
                        <div key={`${it.id}-${iIdx}`} className="attach-stack-item">
                          <div className="attach-thumbs" style={{ width: 44, height: 30 }}>
                            <div className="attach-thumb">
                              <DiagramSvg tplId={it.tplId} paletteId={it.palette} previewUrl={it.previewUrl} compact />
                            </div>
                          </div>
                          <div style={{ minWidth: 0 }}>
                            <strong className="truncate" style={{ maxWidth: 136, display: "block" }}>
                              {it.title}
                            </strong>
                            <div className="muted mono truncate" style={{ maxWidth: 136, fontSize: 10 }}>
                              {it.file || ""}
                            </div>
                          </div>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            style={{ padding: "0 4px" }}
                            title="移出此图"
                            onClick={(e) => {
                              e.stopPropagation();
                              removeSlotItem(sIdx, iIdx);
                            }}
                          >
                            <Icon name="x" size={12} />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              }
              return (
                <div
                  key={slot.id}
                  className="attach-slot is-stack"
                  data-drop-stack-slot={sIdx}
                  title="点击展开查看与单独删减"
                  onClick={() => toggleSlotExpanded(sIdx)}
                >
                  <div className="attach-thumbs">
                    {slot.items.length >= 3 && (
                      <div className="attach-thumb layer-far">
                        <DiagramSvg
                          tplId={slot.items[Math.min(1, slot.items.length - 1)].tplId}
                          paletteId={slot.items[Math.min(1, slot.items.length - 1)].palette}
                          previewUrl={slot.items[Math.min(1, slot.items.length - 1)].previewUrl}
                          compact
                        />
                      </div>
                    )}
                    <div className="attach-thumb layer-back">
                      <DiagramSvg
                        tplId={slot.items[0].tplId}
                        paletteId={slot.items[0].palette}
                        previewUrl={slot.items[0].previewUrl}
                        compact
                      />
                    </div>
                    <div className="attach-thumb layer-front">
                      <DiagramSvg
                        tplId={slot.items[slot.items.length - 1].tplId}
                        paletteId={slot.items[slot.items.length - 1].palette}
                        previewUrl={slot.items[slot.items.length - 1].previewUrl}
                        compact
                      />
                    </div>
                  </div>
                  <div>
                    <strong>叠放 {stackNo}</strong>
                    <div className="muted truncate" style={{ maxWidth: 140, fontSize: 10.5 }}>
                      {slot.items.map((x) => x.title.slice(0, 10)).join(" + ")}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    style={{ padding: "0 4px" }}
                    onClick={(e) => {
                      e.stopPropagation();
                      removeSlot(sIdx);
                    }}
                  >
                    <Icon name="x" size={12} />
                  </button>
                </div>
              );
            }

            const only = slot.items[0];
            return (
              <div key={slot.id} className="attach-slot" data-drop-stack-slot={sIdx}>
                <div className="attach-thumbs">
                  <div className="attach-thumb">
                    <DiagramSvg tplId={only.tplId} paletteId={only.palette} previewUrl={only.previewUrl} compact />
                  </div>
                </div>
                <div>
                  <strong className="truncate" style={{ maxWidth: 130, display: "block" }}>
                    {only.title}
                  </strong>
                  <div className="muted mono truncate" style={{ maxWidth: 130, fontSize: 10.5 }}>
                    {only.file || ""}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ padding: "0 4px" }}
                  onClick={(e) => {
                    e.stopPropagation();
                    removeSlot(sIdx);
                  }}
                >
                  <Icon name="x" size={12} />
                </button>
              </div>
            );
          })}
        </div>
      )}

      <div className="composer-box">
        <div
          ref={statusBarRef}
          className={`composer-status${composerStatus.tone === "thinking" ? " is-thinking" : ""}${composerStatus.tone === "done" ? " is-done" : ""}`}
          aria-live="polite"
        >
          <span className="composer-status-mark" />
          <span className="composer-status-label">{composerStatus.text}</span>
        </div>

        <textarea
          ref={textareaRef}
          className="composer-input"
          id="composer-input"
          placeholder="输入指令，或拖入配图…"
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            const el = e.target;
            el.style.height = "auto";
            el.style.height = `${Math.max(42, Math.min(112, el.scrollHeight))}px`;
          }}
          onKeyDown={(e) => {
            if (e.nativeEvent.isComposing || e.nativeEvent.keyCode === 229) return;
            if (e.key === "Enter" && !e.shiftKey && !composerBusy) {
              e.preventDefault();
              handleSend();
            }
          }}
        />

        <div className="composer-foot">
          <button
            ref={modelBtnRef}
            type="button"
            className={`composer-model-btn${openPop === "model" ? " active" : ""}`}
            title={chatCfg.model + " · " + effortShort(chatCfg.effort) + "（点击调整）"}
            onClick={() => setOpenPop((p) => (p === "model" ? null : "model"))}
          >
            <span className="composer-model-ico"><Icon name="sparkle" size={12} /></span>
            <span className="mono truncate composer-model-name">{chatCfg.model}</span>
            <span className="composer-effort-tag">{effortShort(chatCfg.effort)}</span>
          </button>

          <div className="composer-foot-right">
            {(() => {
              const redN = activeWork.cache.redAlertCount || 0;
              const yellowN = activeWork.cache.yellowAlertCount || 0;
              const toneClass =
                redN > 0 || activeWork.cache.healthLamp === "red"
                  ? " is-red"
                  : yellowN > 0 || activeWork.cache.suspect || activeWork.cache.healthLamp === "yellow"
                    ? " is-yellow"
                    : "";
              const alertSuffix =
                redN > 0
                  ? ` · ${redN}红`
                  : yellowN > 0
                    ? ` · ${yellowN}黄`
                    : "";
              const cacheTitle =
                redN > 0 || yellowN > 0
                  ? `上下文缓存复用 ${activeWork.cache.hitRate}%（${redN} 红 / ${yellowN} 黄告警）· 点击查看详情`
                  : `上下文缓存复用 ${activeWork.cache.hitRate}% · 点击查看详情`;
              return (
                <button
                  ref={cacheBtnRef}
                  type="button"
                  className={"composer-cache-btn" + (activeWork.cache.suspect ? " suspect" : "") + toneClass}
                  title={cacheTitle}
                  onClick={() => setOpenPop((p) => (p === "cache" ? null : "cache"))}
                >
                  <span>
                    <Icon name={redN > 0 || yellowN > 0 || activeWork.cache.suspect ? "alert" : "bolt"} size={11} /> {activeWork.cache.hitRate}%
                    {alertSuffix && <span className="composer-cache-alerts">{alertSuffix}</span>}
                  </span>
                </button>
              );
            })()}
            <button
              ref={tokenBtnRef}
              type="button"
              className={`composer-token-btn${openPop === "token" ? " active" : ""}`}
              title="累计模型吞吐（主轨 + 评委 + 对话子代理，含缓存读取）· 点击查看上下文与分项"
              onClick={() => setOpenPop((p) => (p === "token" ? null : "token"))}
            >
              <span className="composer-token-dot" />
              <span className="mono truncate">
                累计 {fmtTokens(totalTokens(activeWork))} tok
                <span className="composer-tps">{activeWork.tokens.tps && activeWork.tokens.tps > 0
                  ? ` · ${activeWork.tokens.tps.toFixed(1)} tok/s`
                  : ""}</span>
              </span>
            </button>
            <button
              type="button"
              className={`composer-send-btn${hasDraft ? " is-ready" : ""}${composerBusy ? " is-busy" : ""}`}
              title={composerBusy ? "停止处理" : "发送指令"}
              aria-label={composerBusy ? "停止" : "发送"}
              disabled={!composerBusy && !hasDraft}
              onClick={composerBusy ? stopComposerGeneration : handleSend}
            >
              <i className="send-ico-arrow">
                <svg viewBox="0 0 16 16">
                  <path d="M8 13V3M3.5 7.5L8 3l4.5 4.5" />
                </svg>
              </i>
              <i className="send-ico-stop" />
            </button>
          </div>
        </div>
      </div>

      {openPop === "model" && <ChatModelPopover anchorEl={modelBtnRef.current} onClose={closePop} />}
      {openPop === "cache" && <CachePopover anchorEl={cacheBtnRef.current} onClose={closePop} />}
      {openPop === "token" && <TokenPopover anchorEl={tokenBtnRef.current} onClose={closePop} />}
    </div>
  );
}
