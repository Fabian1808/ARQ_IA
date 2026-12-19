import { type ChangeEvent, type DragEvent, useMemo, useRef, useState } from "react";

import {
  formatBytes,
  formatDate,
  plural,
  progressLabel,
  progressPercent,
  shortHash,
  statusLabel,
} from "../format";
import type { Analysis, FileVersion, StoredFile, TaskFilterValues, TaskListItem } from "../types";
import { AnalysisView } from "./AnalysisView";

const DEFAULT_TASK_FILTERS: TaskFilterValues = {
  status: "",
  created_from: "",
  created_to: "",
};

function isActiveAnalysis(status: string): boolean {
  return status === "pending" || status === "running" || status === "cancelling";
}

function taskTone(status: string): string {
  if (status === "failed" || status === "cancelled") {
    return "danger";
  }
  if (status === "completed_with_warnings") {
    return "warning";
  }
  if (isActiveAnalysis(status)) {
    return "neutral";
  }
  return "ok";
}

interface FileWorkspaceProps {
  files: StoredFile[];
  selectedFileId: string | null;
  versions: FileVersion[];
  versionsLoading: boolean;
  analysis: Analysis | null;
  analysisLoading: boolean;
  uploading: boolean;
  tasks: TaskListItem[];
  tasksTotal: number;
  loadingMoreTasks: boolean;
  taskFilters: TaskFilterValues;
  activeTaskId: string | null;
  onTaskFiltersChange: (filters: TaskFilterValues) => void;
  onLoadMoreTasks: () => Promise<void>;
  onUpload: (file: File) => Promise<void>;
  onUploadVersion: (fileId: string, file: File) => Promise<boolean>;
  onSelectFile: (fileId: string) => void;
  onDeleteFile: (file: StoredFile) => Promise<boolean>;
  onAnalyze: (fileId: string) => Promise<void>;
  onCancelAnalysis: (taskId: string) => Promise<void>;
  onSelectTask: (taskId: string) => Promise<void>;
  onOpenReports: () => void;
}

export function FileWorkspace({
  files,
  selectedFileId,
  versions,
  versionsLoading,
  analysis,
  analysisLoading,
  uploading,
  tasks,
  tasksTotal,
  loadingMoreTasks,
  taskFilters,
  activeTaskId,
  onTaskFiltersChange,
  onLoadMoreTasks,
  onUpload,
  onUploadVersion,
  onSelectFile,
  onDeleteFile,
  onAnalyze,
  onCancelAnalysis,
  onSelectTask,
  onOpenReports,
}: FileWorkspaceProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [versionError, setVersionError] = useState<string | null>(null);
  const [uploadingVersion, setUploadingVersion] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [cancelBusy, setCancelBusy] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [fileSearch, setFileSearch] = useState("");
  const selectedFile = files.find((file) => file.id === selectedFileId) ?? null;
  const filteredFiles = useMemo(() => {
    const needle = fileSearch.trim().toLowerCase();
    if (!needle) {
      return files;
    }
    return files.filter((file) => file.filename.toLowerCase().includes(needle));
  }, [files, fileSearch]);
  const fileSearchActive = fileSearch.trim() !== "";
  const taskFiltersActive =
    taskFilters.status !== "" || taskFilters.created_from !== "" || taskFilters.created_to !== "";

  const handleDeleteFile = async (file: StoredFile) => {
    const confirmed = window.confirm(
      `Eliminar el archivo "${file.filename}"? Se borraran sus copias locales; el historial y los reportes se conservan.`,
    );
    if (!confirmed) {
      return;
    }
    setDeletingId(file.id);
    try {
      await onDeleteFile(file);
    } finally {
      setDeletingId(null);
    }
  };

  const handleCancel = async (taskId: string) => {
    setCancelBusy(true);
    try {
      await onCancelAnalysis(taskId);
    } finally {
      setCancelBusy(false);
    }
  };

  const submitDxf = async (file: File | undefined) => {
    if (!file || uploading) {
      return;
    }
    if (!file.name.toLowerCase().endsWith(".dxf")) {
      setUploadError("Solo se aceptan archivos .dxf en ASCII.");
      return;
    }
    setUploadError(null);
    await onUpload(file);
  };

  const handleFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    await submitDxf(file);
  };

  const handleDragEnter = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    if (!uploading) {
      setDragActive(true);
    }
  };

  const handleDragOver = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    if (!uploading && event.dataTransfer) {
      event.dataTransfer.dropEffect = "copy";
    }
  };

  const handleDragLeave = (event: DragEvent<HTMLElement>) => {
    const nextTarget = event.relatedTarget;
    if (nextTarget instanceof Node && event.currentTarget.contains(nextTarget)) {
      return;
    }
    setDragActive(false);
  };

  const handleDrop = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    setDragActive(false);
    void submitDxf(event.dataTransfer?.files?.[0]);
  };

  const handleVersionFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !selectedFile) {
      return;
    }
    if (!file.name.toLowerCase().endsWith(".dxf")) {
      setVersionError("Solo se aceptan archivos .dxf en ASCII.");
      return;
    }
    setVersionError(null);
    setUploadingVersion(true);
    try {
      await onUploadVersion(selectedFile.id, file);
    } finally {
      setUploadingVersion(false);
    }
  };

  return (
    <div className="workspace">
      <section
        className={`card upload-card${dragActive ? " upload-card--active" : ""}`}
        aria-label="Cargar archivo DXF"
        onDragEnter={handleDragEnter}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <div>
          <h3>Cargar plano DXF</h3>
          <p className="muted">
            El original se conserva intacto en <code>originals/</code>; el analisis trabaja sobre
            una copia en <code>working/</code>. Maximo 100 MB.
          </p>
        </div>
        <div className="upload-card__actions">
          <label className="button button--primary upload-button">
            {uploading ? "Subiendo y analizando…" : "Seleccionar DXF"}
            <input
              ref={inputRef}
              type="file"
              accept=".dxf"
              aria-label="Archivo DXF"
              onChange={handleFile}
              disabled={uploading}
              hidden
            />
          </label>
          <p
            className={dragActive ? "upload-card__drop" : "muted upload-card__hint"}
            role={dragActive ? "status" : undefined}
          >
            {dragActive
              ? "Suelte el archivo .dxf para cargarlo"
              : "Tambien puede arrastrar y soltar un archivo .dxf aqui."}
          </p>
        </div>
        {uploadError ? <p className="field-error">{uploadError}</p> : null}
      </section>

      <div className="workspace__grid">
        <section className="card" aria-label="Archivos del proyecto">
          <div className="panel-heading">
            <h3>
              Archivos{" "}
              {fileSearchActive ? (
                <span className="muted">
                  ({filteredFiles.length} de {files.length})
                </span>
              ) : (
                `(${files.length})`
              )}
            </h3>
          </div>
          <div className="filters">
            <label className="field field--grow">
              <span>Buscar archivo</span>
              <input
                type="search"
                value={fileSearch}
                onChange={(event) => setFileSearch(event.target.value)}
                maxLength={150}
                placeholder="Nombre del archivo"
                aria-label="Buscar archivos"
              />
            </label>
          </div>
          {files.length === 0 ? (
            <div className="empty empty--compact">
              <p className="muted">Aun no hay archivos en este proyecto.</p>
            </div>
          ) : filteredFiles.length === 0 ? (
            <div className="empty empty--compact">
              <p className="muted">No hay archivos que coincidan con la busqueda.</p>
              <button
                type="button"
                className="button button--ghost button--small"
                onClick={() => setFileSearch("")}
              >
                Limpiar busqueda
              </button>
            </div>
          ) : (
            <ul className="file-list">
              {filteredFiles.map((file) => (
                <li key={file.id}>
                  <button
                    type="button"
                    className={`file-item${file.id === selectedFileId ? " file-item--active" : ""}`}
                    onClick={() => onSelectFile(file.id)}
                  >
                    <span className="file-item__name">{file.filename}</span>
                    <span className="file-item__meta">
                      {formatBytes(file.size_bytes)} · v{file.version} ·{" "}
                      {formatDate(file.created_at)}
                    </span>
                    <span className="file-item__hash" title={file.sha256}>
                      SHA-256 {shortHash(file.sha256)}
                    </span>
                  </button>
                  <div className="file-item__actions">
                    <span className={`pill pill--${file.status === "ready" ? "ok" : "neutral"}`}>
                      {file.status}
                    </span>
                    <button
                      type="button"
                      className="button button--small button--ghost"
                      onClick={() => void onAnalyze(file.id)}
                      disabled={analysisLoading}
                    >
                      {analysisLoading && file.id === selectedFileId ? "Analizando…" : "Analizar"}
                    </button>
                    <button
                      type="button"
                      className="button button--small button--danger"
                      onClick={() => void handleDeleteFile(file)}
                      disabled={deletingId === file.id}
                      aria-label={`Eliminar ${file.filename}`}
                    >
                      {deletingId === file.id ? "Eliminando…" : "Eliminar"}
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card" aria-label="Historial de analisis">
          <div className="panel-heading">
            <h3>
              Historial de analisis{" "}
              {tasksTotal > tasks.length ? (
                <span className="muted">
                  ({tasks.length} de {tasksTotal})
                </span>
              ) : null}
            </h3>
          </div>
          <div className="filters" role="search" aria-label="Filtros del historial de analisis">
            <label className="field">
              <span>Estado</span>
              <select
                value={taskFilters.status}
                onChange={(event) =>
                  onTaskFiltersChange({
                    ...taskFilters,
                    status: event.target.value as TaskFilterValues["status"],
                  })
                }
                aria-label="Estado del analisis"
              >
                <option value="">Todos los estados</option>
                <option value="active">En curso</option>
                <option value="completed">Completados</option>
                <option value="completed_with_warnings">Con advertencias</option>
                <option value="failed">Con errores</option>
                <option value="cancelled">Cancelados</option>
              </select>
            </label>
            <label className="field">
              <span>Desde</span>
              <input
                type="date"
                value={taskFilters.created_from}
                onChange={(event) =>
                  onTaskFiltersChange({ ...taskFilters, created_from: event.target.value })
                }
                aria-label="Analisis desde"
              />
            </label>
            <label className="field">
              <span>Hasta</span>
              <input
                type="date"
                value={taskFilters.created_to}
                onChange={(event) =>
                  onTaskFiltersChange({ ...taskFilters, created_to: event.target.value })
                }
                aria-label="Analisis hasta"
              />
            </label>
            {taskFiltersActive ? (
              <button
                type="button"
                className="button button--ghost button--small filter-clear"
                onClick={() => onTaskFiltersChange({ ...DEFAULT_TASK_FILTERS })}
              >
                Limpiar filtros
              </button>
            ) : null}
          </div>
          {tasks.length === 0 ? (
            <div className="empty empty--compact">
              <p className="muted">
                {taskFiltersActive
                  ? "No hay analisis que coincidan con los filtros."
                  : "Los analisis ejecutados apareceran aqui."}
              </p>
            </div>
          ) : (
            <ul className="task-list">
              {tasks.map((task) => (
                <li key={task.task_id}>
                  <button
                    type="button"
                    className={`task-item${
                      task.task_id === activeTaskId ? " task-item--active" : ""
                    }`}
                    onClick={() => void onSelectTask(task.task_id)}
                  >
                    <span className="task-item__head">
                      <span className={`pill pill--${taskTone(task.status)}`}>
                        {statusLabel(task.status)}
                      </span>
                      <span className="muted">{formatDate(task.created_at)}</span>
                    </span>
                    <span className="task-item__meta">
                      {task.summary.valid} {plural(task.summary.valid, "valida", "validas")} /{" "}
                      {task.summary.detected}{" "}
                      {plural(task.summary.detected, "polilinea", "polilineas")} ·{" "}
                      {task.summary.warnings}{" "}
                      {plural(task.summary.warnings, "advertencia", "advertencias")}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {tasks.length < tasksTotal ? (
            <div className="list-more">
              <button
                type="button"
                className="button button--ghost button--small"
                onClick={() => void onLoadMoreTasks()}
                disabled={loadingMoreTasks}
              >
                {loadingMoreTasks ? "Cargando…" : `Cargar mas (${tasks.length} de ${tasksTotal})`}
              </button>
            </div>
          ) : null}
        </section>
      </div>

      <section className="card" aria-label="Versiones del archivo">
        <div className="panel-heading">
          <div>
            <h3>
              Versiones del archivo{" "}
              {selectedFile ? <span className="muted">({selectedFile.filename})</span> : null}
            </h3>
            <p className="muted">
              Cada version conserva su original y su copia de trabajo; las anteriores no se
              sobrescriben. Cargar una nueva version no ejecuta el analisis automaticamente.
            </p>
          </div>
          {selectedFile ? (
            <label className="button button--ghost button--small">
              {uploadingVersion ? "Subiendo…" : "Cargar nueva version"}
              <input
                type="file"
                accept=".dxf"
                aria-label="Nueva version DXF"
                onChange={handleVersionFile}
                disabled={uploadingVersion || uploading}
                hidden
              />
            </label>
          ) : null}
        </div>
        {versionError ? <p className="field-error">{versionError}</p> : null}
        {!selectedFile ? (
          <div className="empty empty--compact">
            <p className="muted">Seleccione un archivo para ver y cargar sus versiones.</p>
          </div>
        ) : versionsLoading && versions.length === 0 ? (
          <div className="empty empty--compact">
            <p className="muted">Cargando versiones…</p>
          </div>
        ) : versions.length === 0 ? (
          <div className="empty empty--compact">
            <p className="muted">Aun no hay versiones registradas para este archivo.</p>
          </div>
        ) : (
          <ol className="version-list">
            {versions.map((version) => (
              <li className="version-item" key={version.id}>
                <div className="version-item__head">
                  <span className="version-item__label">
                    <code>v{version.version_number}</code>
                    {version.is_current ? (
                      <span className="pill pill--ok">Actual</span>
                    ) : (
                      <span className="pill pill--neutral">Anterior</span>
                    )}
                  </span>
                  <span className="muted">
                    {formatBytes(version.size_bytes)} · {formatDate(version.created_at)}
                  </span>
                </div>
                <span className="version-item__hash" title={version.sha256}>
                  SHA-256 {shortHash(version.sha256)} · {version.created_by}
                </span>
                {version.previous_sha256 ? (
                  <span className="version-item__meta muted">
                    {version.hash_changed
                      ? "Hash distinto a la version anterior"
                      : "Mismo hash que la version anterior"}{" "}
                    (anterior: {shortHash(version.previous_sha256)})
                  </span>
                ) : (
                  <span className="version-item__meta muted">Version inicial</span>
                )}
              </li>
            ))}
          </ol>
        )}
      </section>

      {analysis && isActiveAnalysis(analysis.status) ? (
        <section
          className="card analysis-progress"
          aria-live="polite"
          aria-label="Analisis en curso"
        >
          <div className="panel-heading">
            <div>
              <h3>{statusLabel(analysis.status)}</h3>
              <p className="muted">
                Etapa: <strong>{progressLabel(analysis.progress)}</strong> · tarea{" "}
                <code>{analysis.task_id.slice(0, 8)}</code>
              </p>
            </div>
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={() => void handleCancel(analysis.task_id)}
              disabled={cancelBusy || analysis.status === "cancelling"}
            >
              {cancelBusy || analysis.status === "cancelling" ? "Cancelando…" : "Cancelar analisis"}
            </button>
          </div>
          <div
            className="progress-bar"
            role="progressbar"
            aria-label="Progreso del analisis"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progressPercent(analysis.progress)}
            aria-valuetext={progressLabel(analysis.progress)}
          >
            <span
              className="progress-bar__fill"
              style={{ width: `${progressPercent(analysis.progress)}%` }}
            />
          </div>
          <p className="muted">
            El analisis se ejecuta en segundo plano; puede seguir usando la interfaz o cancelarlo.
            Los originales no se modifican.
          </p>
        </section>
      ) : analysis ? (
        <div className="card card--flush">
          <AnalysisView analysis={analysis} onOpenReports={onOpenReports} />
        </div>
      ) : (
        <div className="empty">
          <h3>Sin analisis seleccionado</h3>
          <p className="muted">
            Cargue un DXF o elija un analisis del historial para ver areas, perimetros, advertencias
            e inventario.
          </p>
        </div>
      )}
    </div>
  );
}
