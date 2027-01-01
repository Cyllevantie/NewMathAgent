/* Gate and sub-role reasoning effort section extracted from ModelConfigSections. */

import { GATE_ROLES } from "../../data/constants";
import type { EffortLevel } from "../../types/studio";
import { Icon } from "../common/Icon";
import { EffortSelect } from "./ModelSlotRow";

export interface GateEffortsSectionProps {
  sectionNumber: string;
  showResetButton: boolean;
  collapsible: boolean;
  collapsed: boolean;
  onToggleCollapse: () => void;
  gateEfforts: Record<string, EffortLevel>;
  recommendedRoleEfforts: Record<string, EffortLevel>;
  onResetRecommended: () => void;
  onChangeGateEffort: (roleKey: string, next: EffortLevel) => void;
}

export function GateEffortsSection({
  sectionNumber,
  showResetButton,
  collapsible,
  collapsed,
  onToggleCollapse,
  gateEfforts,
  recommendedRoleEfforts,
  onResetRecommended,
  onChangeGateEffort,
}: GateEffortsSectionProps) {
  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
      <div className="section-head-row">
        <strong style={{ fontSize: 15 }}>{sectionNumber} 门禁与审校子角色推理复杂度</strong>
        {showResetButton && (
          <button type="button" className="btn btn-sm" onClick={onResetRecommended}>
            恢复推荐强度
          </button>
        )}
        {collapsible && (
          <button
            type="button"
            className="section-collapse-btn"
            aria-expanded={!collapsed}
            title={collapsed ? "展开门禁与审校子角色推理复杂度" : "收起门禁与审校子角色推理复杂度"}
            onClick={onToggleCollapse}
          >
            {collapsed ? "展开" : "收起"}
            <Icon name={collapsed ? "chevron-down" : "chevron-up"} size={11} />
          </button>
        )}
      </div>
      {!(collapsible && collapsed) && (
        <div className="grid-2">
          {GATE_ROLES.map((r) => (
            <div key={r.key} className="gate-cfg-row">
              <div style={{ minWidth: 0 }}>
                <div style={{ fontWeight: 600 }}>{r.label}</div>
                <div className="muted" style={{ fontSize: 11 }}>
                  推荐：{recommendedRoleEfforts[r.key] || r.rec}
                </div>
              </div>
              <EffortSelect
                style={{ width: 146, flexShrink: 0 }}
                value={gateEfforts[r.key] || r.rec}
                onChange={(next) => onChangeGateEffort(r.key, next)}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
