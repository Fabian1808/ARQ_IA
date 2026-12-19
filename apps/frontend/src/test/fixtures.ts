import type {
  AIStatus,
  Analysis,
  ChatReply,
  FileVersion,
  GeometryPreview,
  Project,
  Report,
  StoredFile,
  TaskListItem,
} from "../types";

export function makeProject(overrides: Partial<Project> = {}): Project {
  return {
    id: "p1",
    name: "Vivienda unifamiliar",
    description: "Proyecto academico de diseno",
    disciplines: ["ARQUITECTURA", "SANITARIAS"],
    status: "active",
    created_at: "2026-12-15T10:00:00Z",
    updated_at: "2026-12-15T10:00:00Z",
    ...overrides,
  };
}

export function makeFile(overrides: Partial<StoredFile> = {}): StoredFile {
  return {
    id: "f1",
    project_id: "p1",
    filename: "fx01_rect_closed_m.dxf",
    extension: ".dxf",
    media_type: "image/vnd.dxf",
    size_bytes: 4096,
    sha256: "a".repeat(64),
    version: 1,
    status: "ready",
    created_at: "2026-12-15T10:01:00Z",
    ...overrides,
  };
}

export function makeFileVersion(overrides: Partial<FileVersion> = {}): FileVersion {
  return {
    id: "v1",
    file_id: "f1",
    version_number: 1,
    sha256: "a".repeat(64),
    size_bytes: 4096,
    created_by: "local_user",
    created_at: "2026-12-15T10:01:00Z",
    is_current: true,
    previous_sha256: null,
    hash_changed: null,
    ...overrides,
  };
}

export function makeAnalysis(overrides: Partial<Analysis> = {}): Analysis {
  return {
    task_id: "t1",
    project_id: "p1",
    file_id: "f1",
    agent_id: "cad_agent",
    action: "analyze_dxf",
    status: "completed",
    execution_mode: "read_only",
    summary: {
      detected: 1,
      valid: 1,
      open: 0,
      invalid: 0,
      warnings: 1,
      entities_total: 1,
      layers: 2,
      texts: 0,
      blocks_definitions: 0,
      block_inserts: 0,
    },
    results: [
      {
        handle: "2F",
        entity_type: "LWPOLYLINE",
        layer: "MUROS",
        closed: true,
        valid: true,
        status: "valid",
        vertex_count: 4,
        has_bulges: false,
        area: 20,
        area_signed: 20,
        perimeter: 18,
        length: 18,
        area_m2: 20,
        perimeter_m: 18,
        self_intersecting: false,
        issues: [],
      },
    ],
    inventory: {
      entity_counts: { LWPOLYLINE: 1 },
      layers: [
        {
          name: "MUROS",
          color: 7,
          linetype: "Continuous",
          entity_count: 1,
          defined_in_table: true,
        },
        { name: "0", color: 7, linetype: "Continuous", entity_count: 0, defined_in_table: true },
      ],
      texts: [],
      blocks: {
        definitions: [],
        inserts: [],
        total_insert_entities: 0,
        modelspace_inserts: 0,
      },
      dimensions: [],
    },
    warnings: [
      {
        code: "units_unknown",
        message: "Unidades no definidas en el dibujo.",
        severity: "warning",
        entity_handle: null,
        layer: null,
        details: null,
      },
    ],
    source: {
      file_id: "f1",
      filename: "fx01_rect_closed_m.dxf",
      file_hash: "a".repeat(64),
      units_code: 6,
      units: "m",
      units_label: "metros",
      units_known: true,
      dxf_version: "AC1024",
      tolerance: 0.000001,
    },
    report_id: "r1",
    report_formats: ["json", "csv", "xlsx"],
    error: null,
    created_at: "2026-12-15T10:02:00Z",
    completed_at: "2026-12-15T10:02:01Z",
    ...overrides,
  };
}

export function makeGeometryPreview(overrides: Partial<GeometryPreview> = {}): GeometryPreview {
  return {
    task_id: "t1",
    file_id: "f1",
    filename: "fx01_rect_closed_m.dxf",
    file_hash: "a".repeat(64),
    units: "m",
    units_label: "metros",
    units_known: true,
    tolerance: 0.000001,
    bounds: { min_x: 0, min_y: 0, max_x: 5, max_y: 4 },
    contours: [
      {
        handle: "2F",
        entity_type: "LWPOLYLINE",
        layer: "MUROS",
        closed: true,
        valid: true,
        status: "valid",
        has_bulges: false,
        points: [
          { x: 0, y: 0 },
          { x: 5, y: 0 },
          { x: 5, y: 4 },
          { x: 0, y: 4 },
        ],
        area: 20,
        area_m2: 20,
        perimeter: 18,
        perimeter_m: 18,
        issues: [],
        truncated: false,
      },
      {
        handle: "3A",
        entity_type: "LWPOLYLINE",
        layer: "MUROS",
        closed: false,
        valid: false,
        status: "open",
        has_bulges: false,
        points: [
          { x: 1, y: 1 },
          { x: 2, y: 1 },
          { x: 2, y: 2 },
        ],
        area: null,
        area_m2: null,
        perimeter: null,
        perimeter_m: null,
        issues: ["open_contour"],
        truncated: false,
      },
    ],
    layers: [
      { name: "MUROS", color: 7, linetype: "Continuous", entity_count: 2, defined_in_table: true },
      { name: "0", color: 7, linetype: "Continuous", entity_count: 0, defined_in_table: true },
    ],
    warnings: [],
    contours_truncated: false,
    ...overrides,
  };
}

export function makeTask(overrides: Partial<TaskListItem> = {}): TaskListItem {
  const analysis = makeAnalysis();
  return {
    task_id: analysis.task_id,
    project_id: analysis.project_id,
    file_id: analysis.file_id,
    action: analysis.action,
    status: analysis.status,
    summary: analysis.summary,
    report_id: analysis.report_id,
    created_at: analysis.created_at,
    completed_at: analysis.completed_at,
    ...overrides,
  };
}

export function makeReport(overrides: Partial<Report> = {}): Report {
  return {
    id: "r1",
    project_id: "p1",
    file_id: "f1",
    task_id: "t1",
    report_type: "area_report",
    title: "Reporte de areas - fx01_rect_closed_m.dxf",
    available_formats: ["json", "csv", "xlsx"],
    files: {
      json: "/api/v1/reports/r1/download?format=json",
      csv: "/api/v1/reports/r1/download?format=csv",
      xlsx: "/api/v1/reports/r1/download?format=xlsx",
    },
    summary: { detected: 1, valid: 1, warnings: 1, entities_total: 1 },
    source: {
      filename: "fx01_rect_closed_m.dxf",
      file_hash: "a".repeat(64),
      units: "m",
      units_label: "metros",
    },
    created_at: "2026-12-15T10:02:01Z",
    ...overrides,
  };
}

export function makeAIStatus(overrides: Partial<AIStatus> = {}): AIStatus {
  return {
    enabled: true,
    provider: "local",
    base_url: "http://127.0.0.1:11434",
    model: "qwen3.5:4b",
    available: true,
    model_available: true,
    models: ["qwen3.5:4b"],
    think: false,
    external_ai_enabled: false,
    timeout_seconds: 120,
    error: null,
    ...overrides,
  };
}

export function makeChatReply(overrides: Partial<ChatReply> = {}): ChatReply {
  return {
    conversation_id: "c1",
    reply: "El area geometrica calculada es 20 m2 y el perimetro 18 m.",
    provider: "ollama",
    model: "qwen3.5:4b",
    duration_ms: 1200,
    context: {
      task_id: "t1",
      report_id: null,
      file_id: "f1",
      filename: "fx01_rect_closed_m.dxf",
      units: "m",
      summary: { detected: 1, valid: 1, open: 0, invalid: 0, warnings: 1 },
      warnings_count: 1,
      context_chars: 1198,
      truncated: false,
      auto_selected: true,
    },
    usage: { prompt_tokens: 800, completion_tokens: 120 },
    warnings: [],
    created_at: "2026-12-15T10:03:00Z",
    ...overrides,
  };
}
