import { type ChangeEvent, useRef, useState } from "react";

import { formatBytes, formatDate, plural, shortHash, statusLabel } from "../format";
import type { Analysis, StoredFile, TaskListItem } from "../types";
import { AnalysisView } from "./AnalysisView";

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
  onAnalyze: (fileId: string) => Promise<void>;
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
  onAnalyze,
  onSelectTask,
  onOpenReports,
}: FileWorkspaceProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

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
            El original se conserva intacto en <code>originals/</code>; el analisis trabaja
            sobre una copia en <code>working/</code>. Maximo 100 MB.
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
                    className={`file-item${
                      file.id === selectedFileId ? " file-item--active" : ""
                    }`}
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
                      {analysisLoading && file.id === selectedFileId
                        ? "Analizando…"
                        : "Analizar"}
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
                      <span className={`pill pill--${task.status === "failed" ? "danger" : "ok"}`}>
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
                {loadingMoreTasks
                  ? "Cargando…"
                  : `Cargar mas (${tasks.length} de ${tasksTotal})`}
              </button>
            </div>
          ) : null}
        </section>
      </div>

      {analysis ? (
        <div className="card card--flush">
          <AnalysisView analysis={analysis} onOpenReports={onOpenReports} />
        </div>
      ) : (
        <div className="empty">
          <h3>Sin analisis seleccionado</h3>
          <p className="muted">
            Cargue un DXF o elija un analisis del historial para ver areas, perimetros,
            advertencias e inventario.
          </p>
        </div>
      )}
    </div>
  );
}
