import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

export function Disclosure({ open, id, className = "", children }: {
  open: boolean;
  id?: string;
  className?: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [opened, setOpened] = useState(open);

  useLayoutEffect(() => {
    if (ref.current) ref.current.inert = !open;
    if (open) setOpened(true);
  }, [open]);

  return (
    <div ref={ref} id={id} className={"ui-disclosure " + className} data-open={open} aria-hidden={!open}>
      <div className="ui-disclosure-content">{(open || opened) && children}</div>
    </div>
  );
}
