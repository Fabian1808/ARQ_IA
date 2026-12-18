import { type ChangeEvent, useRef, useState } from "react";

import {
  formatBytes,
  formatDate,
  plural,
  progressLabel,
  progressPercent,
  shortHash,
  statusLabel,
} from "../format";
import type { Analysis, StoredFile, TaskListItem } from "../types";
import { AnalysisView } from "./AnalysisView";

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
  analysis: Analysis | null;
  analysisLoading: boolean;
  uploading: boolean;
  tasks: TaskListItem[];
  tasksTotal: number;
  loadingMoreTasks: boolean;
  activeTaskId: string | null;
  onLoadMoreTasks: () => Promise<void>;
  onUpload: (file: File) => Promise<void>;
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
  analysis,
  analysisLoading,
  uploading,
  tasks,
  tasksTotal,
  loadingMoreTasks,
  activeTaskId,
  onLoadMoreTasks,
  onUpload,
  onSelectFile,
  onDeleteFile,
  onAnalyze,
  onCancelAnalysis,
  onSelectTask,
  onOpenReports,
}: FileWorkspaceProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [cancelBusy, setCancelBusy] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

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

  const handleFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    if (!file.name.toLowerCase().endsWith(".dxf")) {
      setUploadError("Solo se aceptan archivos .dxf en ASCII.");
      return;
    }
    setUploadError(null);
    await onUpload(file);
  };

  return (
    <div className="workspace">
      <section className="card upload-card" aria-label="Cargar archivo DXF">
        <div>
          <h3>Cargar plano DXF</h3>
          <p className="muted">
            El original se conserva intacto en <code>originals/</code>; el analisis trabaja sobre
            una copia en <code>working/</code>. Maximo 100 MB.
          </p>
        </div>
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
        {uploadError ? <p className="field-error">{uploadError}</p> : null}
      </section>

      <div className="workspace__grid">
        <section className="card" aria-label="Archivos del proyecto">
          <div className="panel-heading">
            <h3>Archivos ({files.length})</h3>
          </div>
          {files.length === 0 ? (
            <div className="empty empty--compact">
              <p className="muted">Aun no hay archivos en este proyecto.</p>
            </div>
          ) : (
            <ul className="file-list">
              {files.map((file) => (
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
          {tasks.length === 0 ? (
            <div className="empty empty--compact">
              <p className="muted">Los analisis ejecutados apareceran aqui.</p>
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
