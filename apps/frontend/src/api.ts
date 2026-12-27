import type {
  AIStatus,
  Analysis,
  AuditEvent,
  AuditFilterValues,
  ChatHistory,
  ChatPayload,
  ChatReply,
  CreateProjectPayload,
  DemoProjectResponse,
  FileVersionList,
  GeometryPreview,
  Paginated,
  Project,
  ProjectListFilters,
  Report,
  ReportFilterValues,
  StoredFile,
  TaskFilterValues,
  TaskListItem,
  TaskListFilters,
  UpdateProjectPayload,
} from "./types";

const DEFAULT_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000/api/v1" : "/api/v1";

/** URL base de la API; se puede cambiar con VITE_API_BASE_URL al compilar. */
export const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_BASE).replace(/\/$/, "");

/** Documentacion interactiva del backend, en el mismo origen en produccion. */
export const DOCS_URL = `${API_BASE.replace(/\/api\/v1$/, "")}/docs`;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;

  constructor(message: string, status: number, code: string, details: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

interface ErrorEnvelope {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
}

function requestSignal(): AbortSignal | undefined {
  if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
    return AbortSignal.timeout(180_000);
  }
  return undefined;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body !== undefined && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
      signal: init.signal ?? requestSignal(),
    });
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Error de red";
    throw new ApiError(
      `No se pudo conectar con el backend local (${reason}). Verifique que uvicorn este en ejecucion.`,
      0,
      "network_error",
    );
  }

  if (!response.ok) {
    let payload: ErrorEnvelope | null;
    try {
      payload = (await response.json()) as ErrorEnvelope;
    } catch {
      payload = null;
    }
    const code = payload?.error?.code ?? `http_${response.status}`;
    const message =
      payload?.error?.message ??
      `La API respondio con estado ${response.status} ${response.statusText}`.trim();
    throw new ApiError(message, response.status, code, payload?.error?.details ?? null);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

function appendParams(path: string, params: Array<[string, string | undefined]>): string {
  const search = new URLSearchParams();
  for (const [key, value] of params) {
    if (value !== undefined && value !== "") {
      search.append(key, value);
    }
  }
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

const TASK_STATUS_FILTERS: Record<TaskFilterValues["status"], string[] | undefined> = {
  "": undefined,
  active: ["pending", "running", "cancelling"],
  completed: ["completed"],
  completed_with_warnings: ["completed_with_warnings"],
  failed: ["failed"],
  cancelled: ["cancelled"],
};

export function taskFiltersToQuery(filters: TaskFilterValues): TaskListFilters {
  return {
    statuses: TASK_STATUS_FILTERS[filters.status],
    created_from: filters.created_from || undefined,
    created_to: filters.created_to || undefined,
  };
}

export function reportFiltersToQuery(filters: ReportFilterValues): {
  q?: string;
  created_from?: string;
  created_to?: string;
} {
  return {
    q: filters.q.trim() || undefined,
    created_from: filters.created_from || undefined,
    created_to: filters.created_to || undefined,
  };
}

export function auditFiltersToQuery(filters: AuditFilterValues): {
  action?: string;
  created_from?: string;
  created_to?: string;
} {
  return {
    action: filters.action || undefined,
    created_from: filters.created_from || undefined,
    created_to: filters.created_to || undefined,
  };
}

export function reportDownloadUrl(reportId: string, format: string): string {
  return `${API_BASE}/reports/${encodeURIComponent(reportId)}/download?format=${encodeURIComponent(
    format,
  )}`;
}

export function describeApiError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Ocurrio un error inesperado.";
}

export const api = {
  listProjects(limit = 50, filters: ProjectListFilters = {}): Promise<Paginated<Project>> {
    return request(
      appendParams("/projects", [
        ["limit", String(limit)],
        ["offset", "0"],
        ["q", filters.q?.trim()],
        ["status", filters.status],
      ]),
    );
  },

  getProject(projectId: string): Promise<Project> {
    return request(`/projects/${encodeURIComponent(projectId)}`);
  },

  createProject(payload: CreateProjectPayload): Promise<Project> {
    return request("/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  createDemoProject(): Promise<DemoProjectResponse> {
    return request("/projects/demo", {
      method: "POST",
    });
  },

  updateProject(projectId: string, payload: UpdateProjectPayload): Promise<Project> {
    return request(`/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteProject(projectId: string): Promise<void> {
    return request(`/projects/${encodeURIComponent(projectId)}`, { method: "DELETE" });
  },

  deleteFile(fileId: string): Promise<void> {
    return request(`/files/${encodeURIComponent(fileId)}`, { method: "DELETE" });
  },

  deleteReport(reportId: string): Promise<void> {
    return request(`/reports/${encodeURIComponent(reportId)}`, { method: "DELETE" });
  },

  listFiles(projectId: string, q = ""): Promise<Paginated<StoredFile>> {
    return request(
      appendParams(`/projects/${encodeURIComponent(projectId)}/files`, [["q", q.trim()]]),
    );
  },

  uploadFile(projectId: string, file: File): Promise<StoredFile> {
    const body = new FormData();
    body.append("file", file);
    return request(`/projects/${encodeURIComponent(projectId)}/files`, {
      method: "POST",
      body,
    });
  },

  listFileVersions(fileId: string): Promise<FileVersionList> {
    return request(`/files/${encodeURIComponent(fileId)}/versions`);
  },

  uploadFileVersion(fileId: string, file: File): Promise<StoredFile> {
    const body = new FormData();
    body.append("file", file);
    return request(`/files/${encodeURIComponent(fileId)}/versions`, {
      method: "POST",
      body,
    });
  },

  analyzeFile(fileId: string): Promise<Analysis> {
    return request(`/files/${encodeURIComponent(fileId)}/analyze`, {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  getTask(taskId: string): Promise<Analysis> {
    return request(`/tasks/${encodeURIComponent(taskId)}`);
  },

  getTaskGeometry(taskId: string): Promise<GeometryPreview> {
    return request(`/tasks/${encodeURIComponent(taskId)}/geometry`);
  },

  cancelTask(taskId: string): Promise<Analysis> {
    return request(`/tasks/${encodeURIComponent(taskId)}/cancel`, {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  listTasks(
    projectId: string,
    limit = 20,
    offset = 0,
    filters: TaskListFilters = {},
  ): Promise<Paginated<TaskListItem>> {
    const params: Array<[string, string | undefined]> = [
      ["limit", String(limit)],
      ["offset", String(offset)],
    ];
    for (const status of filters.statuses ?? []) {
      params.push(["status", status]);
    }
    params.push(["created_from", filters.created_from]);
    params.push(["created_to", filters.created_to]);
    return request(appendParams(`/projects/${encodeURIComponent(projectId)}/tasks`, params));
  },

  listReports(
    projectId: string,
    limit = 20,
    offset = 0,
    filters: { q?: string; created_from?: string; created_to?: string } = {},
  ): Promise<Paginated<Report>> {
    return request(
      appendParams(`/projects/${encodeURIComponent(projectId)}/reports`, [
        ["limit", String(limit)],
        ["offset", String(offset)],
        ["q", filters.q?.trim()],
        ["created_from", filters.created_from],
        ["created_to", filters.created_to],
      ]),
    );
  },

  listAudit(
    projectId: string,
    limit = 20,
    offset = 0,
    filters: { action?: string; created_from?: string; created_to?: string } = {},
  ): Promise<Paginated<AuditEvent>> {
    return request(
      appendParams(`/projects/${encodeURIComponent(projectId)}/audit`, [
        ["limit", String(limit)],
        ["offset", String(offset)],
        ["action", filters.action],
        ["created_from", filters.created_from],
        ["created_to", filters.created_to],
      ]),
    );
  },

  chat(projectId: string, payload: ChatPayload): Promise<ChatReply> {
    return request(`/projects/${encodeURIComponent(projectId)}/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  chatHistory(projectId: string, conversationId?: string): Promise<ChatHistory> {
    const suffix = conversationId
      ? `?conversation_id=${encodeURIComponent(conversationId)}&limit=100`
      : "?limit=100";
    return request(`/projects/${encodeURIComponent(projectId)}/chat/history${suffix}`);
  },

  aiStatus(): Promise<AIStatus> {
    return request("/ai/status");
  },
};
