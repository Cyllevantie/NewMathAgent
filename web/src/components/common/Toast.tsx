/* Transient bottom-right feedback toast banner. */

import { useStudio } from "../../state/StudioContext";

export function Toast() {
  const { toastMessage } = useStudio();
  if (!toastMessage) return null;

  return (
    <div className="toast" role="status" aria-live="polite">
      {toastMessage}
    </div>
  );
}
