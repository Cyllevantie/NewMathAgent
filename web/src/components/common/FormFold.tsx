import type { ReactNode } from "react";
import { Disclosure } from "./Disclosure";

/** Keep the gap inside the fold so it also contracts to zero. */
export function FormFold({ open, enabled = true, spacing = 8, stacked, children }: {
  open: boolean;
  enabled?: boolean;
  spacing?: number;
  stacked?: boolean;
  children: ReactNode;
}) {
  if (!enabled) return <>{children}</>;
  return (
    <Disclosure open={open} className="form-fold" unmountOnExit>
      <div style={{ paddingTop: spacing, display: stacked ? "flex" : "block", flexDirection: "column", gap: spacing }}>
        {children}
      </div>
    </Disclosure>
  );
}
