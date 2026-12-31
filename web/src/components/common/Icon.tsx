/* Hand-drawn SVG icon set (24x24 stroke grid) replacing emoji and typographic glyph icons. */

import { memo, type CSSProperties } from "react";

export type IconName =
  | "check"
  | "x"
  | "pencil"
  | "hourglass"
  | "folder"
  | "folder-open"
  | "file"
  | "image"
  | "eye"
  | "eye-off"
  | "sparkle"
  | "star"
  | "star-filled"
  | "palette"
  | "chart"
  | "tag"
  | "settings"
  | "refresh"
  | "trash"
  | "pin"
  | "timer"
  | "clock"
  | "dice"
  | "archive"
  | "diamond"
  | "pause"
  | "bolt"
  | "download"
  | "upload"
  | "window"
  | "menu"
  | "trend"
  | "lock"
  | "clipboard"
  | "wrench"
  | "magnet"
  | "alert"
  | "square"
  | "dot"
  | "minus"
  | "plus"
  | "arrow-up"
  | "arrow-down"
  | "arrow-left"
  | "arrow-right"
  | "chevron-down"
  | "chevron-up"
  | "chevron-right"
  | "chevrons-left"
  | "chevrons-right"
  | "external"
  | "info"
  | "undo"
  | "redo"
  | "panel-left"
  | "panel-right"
  | "contrast"
  | "fit"
  | "play"
  | "copy"
  | "card"
  | "circle"
  | "line"
  | "formula"
  | "bracket"
  | "cursor"
  | "text"
  | "git-branch"
  | "shield-check"
  | "loader"
  | "split"
  | "chevron-left"
  | "keyboard";

const PATHS: Record<IconName, React.ReactNode> = {
  check: <path d="M5 12.6l4.4 4.4L19 7.4" />,
  x: <path d="M6 6l12 12M18 6L6 18" />,
  pencil: (
    <>
      <path d="M4.5 19.5l3.8-.9L19 7.9l-2.9-2.9L5.4 15.7l-.9 3.8z" />
      <path d="M14.8 6.3l2.9 2.9" />
    </>
  ),
  hourglass: (
    <>
      <path d="M7 4h10M7 20h10" />
      <path d="M7.5 4c0 3.1 2.1 4.6 4.5 6 2.4-1.4 4.5-2.9 4.5-6M7.5 20c0-3.1 2.1-4.6 4.5-6 2.4 1.4 4.5 2.9 4.5 6" />
    </>
  ),
  folder: <path d="M3.5 7.2A2.2 2.2 0 015.7 5h3.6l2 2h7a2.2 2.2 0 012.2 2.2v7.6a2.2 2.2 0 01-2.2 2.2H5.7a2.2 2.2 0 01-2.2-2.2V7.2z" />,
  "folder-open": (
    <>
      <path d="M3.5 7.2A2.2 2.2 0 015.7 5h3.6l2 2h7a2.2 2.2 0 012.2 2.2V11" />
      <path d="M3.5 10.5h17.2l-1.8 7.3a2 2 0 01-1.9 1.5H5.7a2.2 2.2 0 01-2.2-2.2v-6.6z" />
    </>
  ),
  file: (
    <>
      <path d="M6.2 3.5h7l4.8 4.8v12.2H6.2z" />
      <path d="M13.2 3.5v4.8h4.8" />
    </>
  ),
  image: (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2" />
      <circle cx="8.6" cy="9.4" r="1.4" />
      <path d="M20.5 15.6l-4.6-4.6-8.2 8.5" />
    </>
  ),
  eye: (
    <>
      <path d="M2.5 12s3.5-5.8 9.5-5.8S21.5 12 21.5 12s-3.5 5.8-9.5 5.8S2.5 12 2.5 12z" />
      <circle cx="12" cy="12" r="2.7" />
    </>
  ),
  "eye-off": (
    <>
      <path d="M4 4l16 16" />
      <path d="M9.8 6.6A10 10 0 0112 6.2c6 0 9.5 5.8 9.5 5.8a17 17 0 01-3.2 3.8M6.2 8.1A17.5 17.5 0 002.5 12s3.5 5.8 9.5 5.8c1.4 0 2.7-.3 3.9-.8" />
    </>
  ),
  sparkle: (
    <>
      <path d="M12 3.2l1.7 5 5 1.7-5 1.7-1.7 5-1.7-5-5-1.7 5-1.7 1.7-5z" />
      <path d="M18.6 15.8l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7.7-2z" />
    </>
  ),
  star: <path d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8L12 3.6z" />,
  "star-filled": (
    <path
      d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8L12 3.6z"
      fill="currentColor"
    />
  ),
  palette: (
    <>
      <path d="M12 3.8a8.2 8.2 0 100 16.4c1.3 0 1.9-.7 1.9-1.6 0-1.1-.8-1.5-.8-2.5 0-.9.7-1.5 1.7-1.5h1.7a3.7 3.7 0 003.7-3.7c0-4-3.7-7.1-8.2-7.1z" />
      <circle cx="7.8" cy="10.2" r="1" fill="currentColor" stroke="none" />
      <circle cx="10.7" cy="7.4" r="1" fill="currentColor" stroke="none" />
      <circle cx="14.4" cy="7.6" r="1" fill="currentColor" stroke="none" />
    </>
  ),
  chart: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />,
  tag: (
    <>
      <path d="M3.5 12.2L11.8 4h8.2v8.2l-8.3 8.3-8.2-8.3z" />
      <circle cx="15.8" cy="8.2" r="1.2" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2.8v2.6M12 18.6v2.6M2.8 12h2.6M18.6 12h2.6M5.5 5.5l1.8 1.8M16.7 16.7l1.8 1.8M18.5 5.5l-1.8 1.8M7.3 16.7l-1.8 1.8" />
    </>
  ),
  refresh: (
    <>
      <path d="M20 11a8 8 0 10-2.3 5.7" />
      <path d="M20 4.2v6.8h-6.8" />
    </>
  ),
  trash: (
    <>
      <path d="M4 7h16M9.2 7V4.2h5.6V7M6.3 7l1 13.2h9.4l1-13.2" />
      <path d="M10 10.5v6M14 10.5v6" />
    </>
  ),
  pin: (
    <>
      <path d="M12 21s6.8-6 6.8-11.6a6.8 6.8 0 10-13.6 0C5.2 15 12 21 12 21z" />
      <circle cx="12" cy="9.4" r="2.4" />
    </>
  ),
  timer: (
    <>
      <circle cx="12" cy="13.2" r="7" />
      <path d="M12 9.4v3.8l2.4 2.2M9.2 3h5.6" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="8.6" />
      <path d="M12 7.2v5l3.2 2" />
    </>
  ),
  dice: (
    <>
      <rect x="4" y="4" width="16" height="16" rx="3" />
      <circle cx="8.6" cy="8.6" r="1" fill="currentColor" stroke="none" />
      <circle cx="15.4" cy="15.4" r="1" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1" fill="currentColor" stroke="none" />
    </>
  ),
  archive: (
    <>
      <rect x="3.5" y="4" width="17" height="4" rx="1" />
      <path d="M5.2 8v11.5h13.6V8M9.8 12h4.4" />
    </>
  ),
  diamond: <path d="M12 3.2l8.8 8.8-8.8 8.8L3.2 12 12 3.2z" />,
  pause: <path d="M8.5 5v14M15.5 5v14" />,
  bolt: <path d="M13.2 2.5L4.5 13.8h6.4l-1.1 7.7 8.7-11.3h-6.4l1.1-7.7z" />,
  download: <path d="M12 4v15M6.5 13.5L12 19l5.5-5.5M4.5 20.5h15" />,
  upload: <path d="M12 20V5M6.5 10.5L12 5l5.5 5.5M4.5 3.5h15" />,
  window: (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2" />
      <path d="M3.5 9h17" />
    </>
  ),
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  trend: <path d="M3.5 17l5.6-5.6 4 4L20.5 7M14.5 7h6v6" />,
  lock: (
    <>
      <rect x="5" y="10.5" width="14" height="9.5" rx="2" />
      <path d="M8.2 10.5V7.8a3.8 3.8 0 017.6 0v2.7" />
    </>
  ),
  clipboard: (
    <>
      <rect x="5.5" y="4.5" width="13" height="16" rx="2" />
      <rect x="8.8" y="2.8" width="6.4" height="3.6" rx="1" />
      <path d="M9 10.5h6M9 14h6M9 17.2h4" />
    </>
  ),
  wrench: (
    <>
      <path d="M14.8 6.4a3.8 3.8 0 105 5L11.2 20l-4 1 1-4 8.8-8.8z" />
      <path d="M14.8 6.4l2.8 2.8" />
    </>
  ),
  magnet: (
    <>
      <path d="M6 4.2v8.4a6 6 0 0012 0V4.2h-4.2v8.4a1.8 1.8 0 01-3.6 0V4.2H6z" />
      <path d="M6 8.2h4.2M13.8 8.2H18" />
    </>
  ),
  alert: (
    <>
      <path d="M12 3.4l9.6 17H2.4L12 3.4z" />
      <path d="M12 9.4v4.8" />
      <circle cx="12" cy="17.1" r="0.8" fill="currentColor" stroke="none" />
    </>
  ),
  square: <rect x="5" y="5" width="14" height="14" rx="2" />,
  dot: <circle cx="12" cy="12" r="3.2" fill="currentColor" stroke="none" />,
  minus: <path d="M5 12h14" />,
  plus: <path d="M12 5v14M5 12h14" />,
  "arrow-up": <path d="M12 20V4M6 10l6-6 6 6" />,
  "arrow-down": <path d="M12 4v16M6 14l6 6 6-6" />,
  "arrow-left": <path d="M20 12H4M10 6l-6 6 6 6" />,
  "arrow-right": <path d="M4 12h16M14 6l6 6-6 6" />,
  "chevron-down": <path d="M6 9l6 6 6-6" />,
  "chevron-up": <path d="M6 15l6-6 6 6" />,
  "chevron-right": <path d="M9 6l6 6-6 6" />,
  "chevrons-left": <path d="M11.5 6l-6 6 6 6M18.5 6l-6 6 6 6" />,
  "chevrons-right": <path d="M12.5 6l6 6-6 6M5.5 6l6 6-6 6" />,
  external: <path d="M14 4h6v6M20 4l-9 9M10.5 6H5.5v13h13v-5" />,
  info: (
    <>
      <circle cx="12" cy="12" r="8.8" />
      <path d="M12 10.8v5.4" />
      <circle cx="12" cy="7.9" r="0.8" fill="currentColor" stroke="none" />
    </>
  ),
  undo: <path d="M9 5.5L4.5 10 9 14.5M5 10h8.5a5 5 0 010 10H11" />,
  redo: <path d="M15 5.5L19.5 10 15 14.5M19 10h-8.5a5 5 0 000 10H13" />,
  "panel-left": (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2" />
      <path d="M9.5 4.5v15" />
    </>
  ),
  "panel-right": (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2" />
      <path d="M14.5 4.5v15" />
    </>
  ),
  contrast: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 3.5a8.5 8.5 0 010 17z" fill="currentColor" stroke="none" />
    </>
  ),
  fit: <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />,
  play: <path d="M7.5 4.8l11.5 7.2-11.5 7.2V4.8z" fill="currentColor" />,
  copy: (
    <>
      <rect x="8.5" y="8.5" width="11.5" height="11.5" rx="2" />
      <path d="M15.5 8.5V6.5a2 2 0 00-2-2H6.5a2 2 0 00-2 2v7a2 2 0 002 2h2" />
    </>
  ),
  card: (
    <>
      <rect x="4" y="5" width="16" height="14" rx="2" />
      <path d="M4 9h16" />
    </>
  ),
  circle: <circle cx="12" cy="12" r="7.5" />,
  line: (
    <>
      <path d="M5 19L19 5" />
      <circle cx="5" cy="19" r="1.8" />
      <circle cx="19" cy="5" r="1.8" />
    </>
  ),
  formula: <path d="M17.5 5H7l5 7-5 7h10.5" />,
  bracket: <path d="M7 4v16h10M7 4h5M7 20h5" />,
  cursor: <path d="M5 3l14 8-6.2 1.8L10.5 19 5 3z" />,
  text: <path d="M5 6h14M12 6v12M9 18h6" />,
  "git-branch": (
    <>
      <circle cx="6" cy="5" r="2.1" />
      <circle cx="6" cy="19" r="2.1" />
      <circle cx="18" cy="9" r="2.1" />
      <path d="M6 7.1v9.8M18 11.1c0 3.2-3 3.9-8 4.4-2 .2-3.2.5-4 1.4" />
    </>
  ),
  "shield-check": (
    <>
      <path d="M12 3.2l7.2 2.8v5.6c0 4.4-3 7.9-7.2 9.2-4.2-1.3-7.2-4.8-7.2-9.2V6L12 3.2z" />
      <path d="M8.6 12.1l2.4 2.4 4.4-4.7" />
    </>
  ),
  loader: (
    <>
      <path d="M12 3.5v3.2M12 17.3v3.2M3.5 12h3.2M17.3 12h3.2M5.9 5.9l2.3 2.3M15.8 15.8l2.3 2.3M18.1 5.9l-2.3 2.3M8.2 15.8l-2.3 2.3" />
    </>
  ),
  split: (
    <>
      <path d="M5 5v14M5 12h6l5-4h3M11 12l5 4h3" />
      <circle cx="19" cy="8" r="1.6" />
      <circle cx="19" cy="16" r="1.6" />
    </>
  ),
  "chevron-left": <path d="M14.5 6l-6 6 6 6" />,
  keyboard: (
    <>
      <rect x="2.8" y="6.5" width="18.4" height="11" rx="2" />
      <path d="M6.5 10h1M10 10h1M13.5 10h1M17 10h1M8 13.8h8" />
    </>
  ),
};

export const Icon = memo(function Icon({
  name,
  size = 14,
  className,
  style,
  title,
}: {
  name: IconName;
  size?: number;
  className?: string;
  style?: CSSProperties;
  title?: string;
}) {
  return (
    <svg
      className={`nma-icon${className ? ` ${className}` : ""}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      role={title ? "img" : undefined}
      style={{ flexShrink: 0, display: "inline-block", verticalAlign: "-0.16em", ...style }}
    >
      {title ? <title>{title}</title> : null}
      {PATHS[name]}
    </svg>
  );
});
