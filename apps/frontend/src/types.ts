/** Contratos HTTP de ARQ-AI (v1) usados por la interfaz web. */

export interface Project {
  id: string;
  name: string;
  description: string;
  disciplines: string[];
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  limit?: number;
  offset?: number;
}

export interface StoredFile {
  id: string;
  project_id: string;
  filename: string;
  extension: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
  version: number;
  status: string;
  created_at: string;
}

export interface FileVersion {
  id: string;
  file_id: string;
  version_number: number;
  sha256: string;
  size_bytes: number;
  created_by: string;
  created_at: string;
  is_current: boolean;
  previous_sha256: string | null;
  hash_changed: boolean | null;
}

export interface FileVersionList {
  items: FileVersion[];
  total: number;
  current_version: number;
}

export interface SummaryInfo {
  detected: number;
  valid: number;
  open: number;
  invalid: number;
  warnings: number;
  entities_total: number;
  layers: number;
  texts: number;
  blocks_definitions: number;
  block_inserts: number;
}

export interface PolylineResult {
  handle: string;
  entity_type: string;
  layer: string;
  closed: boolean;
  valid: boolean;
  status: string;
  vertex_count: number;
  has_bulges: boolean;
  area: number | null;
  area_signed: number | null;
  perimeter: number | null;
  length: number;
  area_m2: number | null;
  perimeter_m: number | null;
  self_intersecting: boolean;
  issues: string[];
}

export interface WarningItem {
  code: string;
  message: string;
  severity: string;
  entity_handle: string | null;
  layer: string | null;
  details?: Record<string, unknown> | null;
}

export interface SourceInfo {
  file_id: string;
  filename: string;
  file_hash: string;
  units_code: number;
  units: string;
  units_label: string;
  units_known: boolean;
  dxf_version: string;
  tolerance: number;
}

export interface LayerInfo {
  name: string;
  color: number | null;
  linetype: string | null;
  entity_count: number;
  defined_in_table: boolean;
}

export interface TextInfo {
  handle: string;
  entity_type: string;
  layer: string;
  text: string;
  x: number;
  y: number;
  out_of_bounds: boolean;
}

export interface BlockDefinitionInfo {
  name: string;
  entity_count: number;
  nested_blocks: string[];
}

export interface BlockInsertInfo {
  handle: string;
  name: string;
  layer: string;
  x: number;
  y: number;
  container: string;
}

export interface BlocksInfo {
  definitions: BlockDefinitionInfo[];
  inserts: BlockInsertInfo[];
  total_insert_entities: number;
  modelspace_inserts: number;
}

export interface DimensionInfo {
  handle: string;
  layer: string;
  dimtype: number;
  text: string;
  measurement: number | null;
}

export interface InventoryInfo {
  entity_counts: Record<string, number>;
  layers: LayerInfo[];
  texts: TextInfo[];
  blocks: BlocksInfo;
  dimensions: DimensionInfo[];
}

export interface Analysis {
  task_id: string;
  project_id: string;
  file_id: string | null;
  agent_id: string;
  action: string;
  status: string;
  execution_mode: string;
  summary: SummaryInfo;
  results: PolylineResult[];
  inventory: InventoryInfo;
  warnings: WarningItem[];
  source: SourceInfo | null;
  report_id: string | null;
  report_formats: string[];
  progress?: string | null;
  error: Record<string, unknown> | null;
  created_at: string;
  completed_at: string | null;
}

export interface TaskListItem {
  task_id: string;
  project_id: string;
  file_id: string | null;
  action: string;
  status: string;
  summary: SummaryInfo;
  report_id: string | null;
  progress?: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface PreviewPoint {
  x: number;
  y: number;
}

export interface ContourPreview {
  handle: string;
  entity_type: string;
  layer: string;
  closed: boolean;
  valid: boolean;
  status: string;
  has_bulges: boolean;
  points: PreviewPoint[];
  area: number | null;
  area_m2: number | null;
  perimeter: number | null;
  perimeter_m: number | null;
  issues: string[];
  truncated: boolean;
}

export interface GeometryBounds {
  min_x: number;
  min_y: number;
  max_x: number;
  max_y: number;
}

export interface GeometryPreview {
  task_id: string;
  file_id: string | null;
  filename: string;
  file_hash: string;
  units: string;
  units_label: string;
  units_known: boolean;
  tolerance: number;
  bounds: GeometryBounds | null;
  contours: ContourPreview[];
  layers: LayerInfo[];
  warnings: WarningItem[];
  contours_truncated: boolean;
}

export interface Report {
  id: string;
  project_id: string;
  file_id: string | null;
  task_id: string | null;
  report_type: string;
  title: string;
  available_formats: string[];
  files: Record<string, string>;
  summary: Partial<SummaryInfo>;
  source: Partial<SourceInfo>;
  created_at: string;
}

export interface ChatContext {
  task_id: string | null;
  report_id: string | null;
  file_id: string | null;
  filename: string | null;
  units: string | null;
  summary: Partial<SummaryInfo>;
  warnings_count: number;
  context_chars: number;
  truncated: boolean;
  auto_selected: boolean;
}

export interface ChatReply {
  conversation_id: string;
  reply: string;
  provider: string;
  model: string;
  duration_ms: number;
  context: ChatContext;
  usage: {
    prompt_tokens: number | null;
    completion_tokens: number | null;
  };
  warnings: string[];
  created_at: string;
}

export interface ChatHistoryItem {
  id: string;
  conversation_id: string;
  role: string;
  content: string;
  provider: string | null;
  model: string | null;
  created_at: string;
}

export interface ChatHistory {
  items: ChatHistoryItem[];
  total: number;
  limit: number;
  conversation_id: string | null;
}

export interface AIStatus {
  enabled: boolean;
  provider: string;
  base_url: string;
  model: string;
  available: boolean;
  model_available: boolean;
  models: string[];
  think: boolean;
  external_ai_enabled: boolean;
  timeout_seconds: number;
  error: string | null;
}

export interface CreateProjectPayload {
  name: string;
  description: string;
  disciplines: string[];
}

export interface DemoProjectResponse {
  project: Project;
  file: StoredFile;
  task: Analysis;
  reused: boolean;
}

export interface UpdateProjectPayload {
  name?: string;
  description?: string;
  disciplines?: string[];
  status?: "active" | "archived";
}

export interface ProjectListFilters {
  q?: string;
  status?: "active" | "archived";
}

export interface TaskListFilters {
  statuses?: string[];
  created_from?: string;
  created_to?: string;
}

export interface TaskFilterValues {
  status: "" | "active" | "completed" | "completed_with_warnings" | "failed" | "cancelled";
  created_from: string;
  created_to: string;
}

export interface ReportFilterValues {
  q: string;
  created_from: string;
  created_to: string;
}

export interface AuditFilterValues {
  action: string;
  created_from: string;
  created_to: string;
}

export interface AuditEvent {
  id: string;
  project_id: string | null;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ChatPayload {
  message: string;
  conversation_id?: string;
  task_id?: string;
  report_id?: string;
  include_analysis_context: boolean;
  history_limit?: number;
}
