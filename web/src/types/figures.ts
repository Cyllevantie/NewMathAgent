/* Domain types for scientific palettes, colormaps, DiagramScene v1, Figure Atlas, Workbench, and 4-artist candidates. */

export interface ScientificPalette {
  id: string;
  name: string;
  source: string;
  curated?: boolean;
  colors: string[];
}

export interface ScientificColormap {
  id: string;
  name: string;
  kind: "sequential" | "diverging";
  stops: string[];
}

export interface RoleColorSlot {
  solid: string;
  tint: string;
  soft: string;
  ink: string;
}

export interface DerivedPaletteTokens {
  colors: string[];
  slots: RoleColorSlot[];
  neutral: {
    canvasBg: string;
    wireStroke: string;
    inkPrimary: string;
    inkMuted: string;
    gridLine: string;
  };
  cmap: ScientificColormap;
}

export interface SciIconDef {
  id: string;
  name: string;
  cat: string;
  d: string;
}

export interface SceneGroup {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  role: string;
  dashed?: boolean;
  fill?: string;
  stroke?: string;
  hidden?: boolean;
  locked?: boolean;
}

export interface SceneNodeStyle {
  fill?: string;
  stroke?: string;
  textColor?: string;
  sw?: number;
  r?: number;
  dash?: boolean;
  alpha?: number;
  fontFamily?: "sans" | "serif" | "mono" | string;
  fontSize?: number;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  align?: "left" | "center" | "right";
  emphasized?: boolean;
}

export interface SceneNode {
  id: string;
  kind: "card" | "rect" | "pill" | "diamond" | "math" | "title" | "rule" | string;
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  secondary?: string;
  formula?: string;
  icon?: string;
  role: string;
  rotate?: number;
  hidden?: boolean;
  locked?: boolean;
  style?: SceneNodeStyle;
}

export interface SceneEdge {
  id: string;
  from: string;
  to: string;
  fromPort?: "top" | "right" | "bottom" | "left" | string;
  toPort?: "top" | "right" | "bottom" | "left" | string;
  kind?: "ortho" | "curve" | "straight" | string;
  arrow?: "end" | "both" | "none" | string;
  dashed?: boolean;
  sw?: number;
  color?: string;
  label?: string;
  offset?: number;
  hidden?: boolean;
}

export interface DiagramScene {
  schema_version?: number;
  canvas: {
    w: number;
    h: number;
    paper_width_mm?: number;
    bg?: string;
  };
  groups: SceneGroup[];
  nodes: SceneNode[];
  edges: SceneEdge[];
}

export interface FlowchartTemplateItem {
  id: string;
  title: string;
  name: string;
  category: string;
  section: string;
  desc: string;
  keywords: string[];
  tags?: string[];
  origin_journal?: string;
  file: string;
  scene_file?: string;
  render_mode?: "html" | "scene";
  source_group?: string;
  width_px?: number;
  height_px?: number;
  nodes?: string[];
  scene?: DiagramScene;
}

export type ChartColorScope = "live" | "cmap" | "locked";

export interface SciChartCatalogItem {
  id: string;
  index: string;
  name: string;
  en?: string;
  family: string;
  family_key: string;
  scope: ChartColorScope;
  source_group?: string;
  tags?: string[];
  origin_journal?: string;
  svg_file?: string;
  script_file?: string;
  preview_kind?: string;
  seed?: number;
  weight?: string;
  composition?: string;
  data_shape?: string;
  desc: string;
  when?: string;
  avoid?: string;
  fallback?: string;
  required_fields?: string[];
}

export interface FigureColorPrefs {
  active_palette_id: string;
  active_cmap_id: string;
  active_alpha_pct?: number;
  active_custom_colors?: string[];
  active_custom_cmap_stops?: string[];
  favorite_palettes: string[];
  favorite_colormaps: string[];
  custom_palettes: ScientificPalette[];
  custom_colormaps: ScientificColormap[];
  palette_renames: Record<string, string>;
  colormap_renames: Record<string, string>;
}

export interface ReferencePoolItem {
  id: string;
  name: string;
  filename: string;
  grammar: string;
  style_tags: string[];
  width: number;
  height: number;
  aspect: number;
  notes: string;
  license: string;
  builtin: boolean;
  image_url: string;
}

export interface StudioProposalItem {
  id: string;
  region: string;
  title: string;
  detail: string;
  impact: "high" | "medium";
}

export interface StudioStateEntry {
  state: number;
  mode: string;
  score: number;
  note: string;
  saved_at: string;
  has_png: boolean;
}

export interface StudioProofReport {
  verdict?: string;
  vision_available?: boolean;
  dual_model?: boolean;
  reviewers?: Array<{ role: string; model: string; exit_code: number; issue_count: number }>;
  confirmed_issues?: Array<{ code?: string; severity?: string; location?: string; description?: string; fix_hint?: string; reviewer?: string }>;
  notes?: string[];
  corrected?: boolean;
  before_after_path?: string;
  checked_at?: string;
}

export interface FigureCandidateItem {
  artist_id: string;
  artist_title: string;
  emphasis: string;
  score: number;
  mechanical_passed: boolean;
  min_font_pt: number;
  drawing_count?: number;
  model_id?: string;
  reference_id?: string;
  render_engine?: string;
  palette_id?: string;
  palette_colors?: string[];
  states_count?: number;
  png_path?: string;
  pdf_path?: string;
  generated_at?: string;
  selected: boolean;
  preview_url: string;
  notes?: string[];
  issues?: Array<{ code?: string; severity?: string; description?: string }>;
}

export interface DataChartOverlayAnnotation {
  id: string;
  kind: "badge" | "formula" | "highlight" | "bracket" | "note" | "callout" | "arrow" | "star";
  x: number;
  y: number;
  w?: number;
  h?: number;
  text: string;
  formula?: string;
  color?: string;
  bg?: string;
  fontSize?: number;
  bold?: boolean;
  role?: string;
}

export interface DataChartStyleOpts {
  lineWidth?: number;
  fontSize?: number;
  fontFamily?: "sans" | "serif" | "mono" | string;
  gridMode?: "y" | "both" | "dashed" | "solid" | "none";
  legendLoc?: "upper-right" | "upper-left" | "top-right" | "top-left" | "bottom" | "none";
  aspect?: number;
  title?: string;
  xlabel?: string;
  ylabel?: string;
  seriesColors?: string[] | null;
}

export interface AtlasFloatingPreview {
  id: string;
  kind: "flowchart" | "chart";
  targetId: string;
  title: string;
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
  minimized: boolean;
}

export type HtmlDomElementKind = "card" | "badge" | "text" | "formula" | "illustration" | "arrow";

export interface HtmlDomElementInfo {
  eid: string;
  kind: HtmlDomElementKind;
  tagName: string;
  label: string;
  text: string;
  dx: number;
  dy: number;
  scale: number;
  fontSize: number;
  fontFamily: "sans" | "serif" | "mono";
  bold: boolean;
  italic: boolean;
  underline: boolean;
  align: "left" | "center" | "right";
  color: string;
  background: string;
  borderColor: string;
  borderWidth: number;
  borderRadius: number;
  hidden: boolean;
  protected: boolean;
}

export interface WorkbenchItemState {
  key: string;
  sourceWorkId?: string;
  sourceFigId?: string;
  title: string;
  caption: string;
  mode: "scene" | "data" | "html_live";
  paletteId: string;
  customColors?: string[] | null;
  alphaPct?: number;
  cmapId: string;
  customCmapStops?: string[] | null;
  customCmapKind?: "sequential" | "diverging";
  scene?: DiagramScene;
  htmlContent?: string;
  htmlWidthPx?: number;
  htmlHeightPx?: number;
  svgContent?: string;
  svgWidthPx?: number;
  svgHeightPx?: number;
  svgColorScope?: "live" | "cmap" | "both" | "none" | string;
  chartId?: string;
  previewUrl?: string;
  hasPythonSource?: boolean;
  styleOpts?: DataChartStyleOpts;
  annotations: DataChartOverlayAnnotation[];
  dirty?: boolean;
}
