export interface TransferFrame {
  mode: "download" | "upload";
  compact: boolean;
  label?: string;
  name?: string;
  done?: string;
  hover?: number;
  count?: number;
}

export function createTransferArt(root: Element, viewBox?: string): (frame: number, options: TransferFrame) => void;
