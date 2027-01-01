import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

export function Disclosure({ open, id, className = "", unmountOnExit = false, children }: {
  open: boolean;
  id?: string;
  className?: string;
  unmountOnExit?: boolean;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [opened, setOpened] = useState(open);

  useLayoutEffect(() => {
    if (ref.current) ref.current.inert = !open;
    if (open) {
      setOpened(true);
    } else if (unmountOnExit && opened) {
      // Form controls stay mounted through the closing transition only. If the
      // user reverses the fold, its old completion must not remove the content.
      const transitions = ref.current?.getAnimations?.() ?? [];
      if (!transitions.length) {
        setOpened(false);
        return;
      }
      let cancelled = false;
      void Promise.allSettled(transitions.map((t) => t.finished)).then(() => {
        if (!cancelled) setOpened(false);
      });
      return () => { cancelled = true; };
    }
  }, [open, opened, unmountOnExit]);

  return (
    <div ref={ref} id={id} className={"ui-disclosure " + className} data-open={open} aria-hidden={!open}>
      <div className="ui-disclosure-content">{(open || opened) && children}</div>
    </div>
  );
}
