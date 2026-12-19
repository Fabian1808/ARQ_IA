import type {
  AIStatus,
  Analysis,
  AuditEvent,
  ChatHistory,
  ChatPayload,
  ChatReply,
  CreateProjectPayload,
  FileVersionList,
  GeometryPreview,
  Paginated,
  Project,
  Report,
  StoredFile,
  TaskListItem,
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
  listProjects(limit = 50): Promise<Paginated<Project>> {
    return request(`/projects?limit=${limit}&offset=0`);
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

  listFiles(projectId: string): Promise<Paginated<StoredFile>> {
    return request(`/projects/${encodeURIComponent(projectId)}/files`);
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

  listTasks(projectId: string, limit = 20, offset = 0): Promise<Paginated<TaskListItem>> {
    return request(
      `/projects/${encodeURIComponent(projectId)}/tasks?limit=${limit}&offset=${offset}`,
    );
  },

  listReports(projectId: string, limit = 20, offset = 0): Promise<Paginated<Report>> {
    return request(
      `/projects/${encodeURIComponent(projectId)}/reports?limit=${limit}&offset=${offset}`,
    );
  },

  listAudit(projectId: string, limit = 20, offset = 0): Promise<Paginated<AuditEvent>> {
    return request(
      `/projects/${encodeURIComponent(projectId)}/audit?limit=${limit}&offset=${offset}`,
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
