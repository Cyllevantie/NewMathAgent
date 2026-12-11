/** Permanent top banner showing embedded runtime compaction mode and active workspace context. */

import { Cpu, ShieldCheck, AlertTriangle } from "lucide-react";
import type { HealthInfo } from "../api/types";

interface EngineBannerProps {
  health: HealthInfo | null;
  activeProjectName?: string;
}

export function EngineBanner({ health, activeProjectName }: EngineBannerProps) {
  const isCustom = health?.engine_mode === "custom";
  return (
    <header className="engine-banner">
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        {isCustom ? (
          <span className="badge badge-green">
            <ShieldCheck size={13} />
            定制内核已启用（动态小切 + 锚点硬压）
          </span>
        ) : (
          <span className="badge badge-yellow">
            <AlertTriangle size={13} />
            原版降级模式（动态小切已自动关闭）
          </span>
        )}
        <span className="muted mono" style={{ fontSize: 11.5 }}>
          <Cpu size={12} style={{ verticalAlign: "-2px", marginRight: 4 }} />
          {health?.engine_source || "检测中..."}
        </span>
      </div>
      {activeProjectName && (
        <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--text-primary)" }}>
          当前工作区：{activeProjectName}
        </div>
      )}
    </header>
  );
}
