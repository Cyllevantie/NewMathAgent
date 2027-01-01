/* Reusable model route row card + effort selector shared across primary, chat, stage, artist, and vision slots. */

import React from "react";
import { EFFORT_LEVELS } from "../../data/constants";
import type { EffortLevel } from "../../types/studio";
import { Icon } from "../common/Icon";
import { Disclosure } from "../common/Disclosure";
import { StyledSelect } from "../common/StyledSelect";
import { ModelRouteSelect } from "./ModelRouteSelect";
import { RouteEndpointDrawer } from "./RouteEndpointDrawer";

export function EffortSelect({
  value,
  onChange,
  style,
}: {
  value: EffortLevel;
  onChange: (next: EffortLevel) => void;
  style?: React.CSSProperties;
}) {
  const hasCurrent = EFFORT_LEVELS.some((lv) => lv.id === value);
  const options = [
    ...(!hasCurrent && value === "enabled" ? [{ value: "enabled", label: "开启 (enabled)" }] : []),
    ...EFFORT_LEVELS.map((lv) => ({ value: lv.id, label: lv.label })),
  ];
  return (
    <StyledSelect
      value={value}
      options={options}
      onChange={(next) => onChange(next as EffortLevel)}
      ariaLabel="推理复杂度"
      style={style}
    />
  );
}

export interface ModelSlotRowProps {
  title: React.ReactNode;
  subtitle: React.ReactNode;
  headerExtra?: React.ReactNode;
  compact?: boolean;
  selectProps: React.ComponentProps<typeof ModelRouteSelect>;
  middleControl?: React.ReactNode;
  drawerOpen: boolean;
  drawerToggleActive?: boolean;
  drawerToggleLabel?: string;
  onToggleDrawer: () => void;
  drawerProps: React.ComponentProps<typeof RouteEndpointDrawer>;
  children?: React.ReactNode;
}

export function ModelSlotRow({
  title,
  subtitle,
  headerExtra,
  compact = false,
  selectProps,
  middleControl,
  drawerOpen,
  drawerToggleActive = false,
  drawerToggleLabel = "自定义接口",
  onToggleDrawer,
  drawerProps,
  children,
}: ModelSlotRowProps) {
  return (
    <div className="stage-cfg-card">
      <div className={compact ? "stage-cfg-row is-compact" : "stage-cfg-row"}>
        <div>
          <strong style={{ fontSize: compact ? 12.5 : 13 }}>{title}</strong>
          <div className="muted" style={{ fontSize: compact ? 10.5 : 11 }}>
            {subtitle}
          </div>
          {headerExtra}
        </div>
        <ModelRouteSelect {...selectProps} />
        {middleControl}
        <button
          type="button"
          className={`btn route-toggle-btn${drawerToggleActive || drawerOpen ? " btn-soft" : ""}`}
          aria-expanded={drawerOpen}
          onClick={onToggleDrawer}
        >
          <span>{drawerToggleLabel}</span>
          <Icon name="chevron-down" className="disclosure-chevron" size={11} />
        </button>
      </div>
      <Disclosure open={drawerOpen} unmountOnExit>
        <RouteEndpointDrawer {...drawerProps} />
      </Disclosure>
      {children}
    </div>
  );
}
