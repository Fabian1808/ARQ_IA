import { type FormEvent, useState } from "react";

import { plural } from "../format";
import type { Project, UpdateProjectPayload } from "../types";

interface ProjectHeaderProps {
  project: Project;
  fileCount: number;
  tasksTotal: number;
  reportsTotal: number;
  onUpdate: (projectId: string, payload: UpdateProjectPayload) => Promise<boolean>;
  onDelete: (project: Project) => Promise<boolean>;
}

export function ProjectHeader({
  project,
  fileCount,
  tasksTotal,
  reportsTotal,
  onUpdate,
  onDelete,
}: ProjectHeaderProps) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(project.name);
  const [description, setDescription] = useState(project.description);
  const [disciplines, setDisciplines] = useState(project.disciplines.join(", "));
  const [busy, setBusy] = useState(false);

  const startEditing = () => {
    setName(project.name);
    setDescription(project.description);
    setDisciplines(project.disciplines.join(", "));
    setEditing(true);
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanName = name.trim();
    if (!cleanName) {
      return;
    }
    setBusy(true);
    try {
      const ok = await onUpdate(project.id, {
        name: cleanName,
        description: description.trim(),
        disciplines: disciplines
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
      });
      if (ok) {
        setEditing(false);
      }
    } finally {
      setBusy(false);
    }
  };

  const toggleArchive = async () => {
    setBusy(true);
    try {
      await onUpdate(project.id, {
        status: project.status === "archived" ? "active" : "archived",
      });
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    const confirmed = window.confirm(
      `Eliminar el proyecto "${project.name}"? Se borraran sus archivos locales, analisis y reportes.`,
    );
    if (!confirmed) {
      return;
    }
    setBusy(true);
    try {
      await onDelete(project);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="project-header" aria-label="Proyecto seleccionado">
      <div>
        <div className="project-header__title">
          <h2>{project.name}</h2>
          {project.status === "archived" ? (
            <span className="pill pill--warning">Archivado</span>
          ) : null}
        </div>
        {project.description ? <p className="muted">{project.description}</p> : null}
        <div className="tag-row">
          {project.disciplines.map((discipline) => (
            <span className="tag" key={discipline}>
              {discipline}
            </span>
          ))}
        </div>
      </div>
      <div className="project-header__side">
        <div className="project-header__meta muted">
          <span>
            {fileCount} {plural(fileCount, "archivo", "archivos")}
          </span>
          <span>
            {tasksTotal} {plural(tasksTotal, "analisis", "analisis")}
          </span>
          <span>
            {reportsTotal} {plural(reportsTotal, "reporte", "reportes")}
          </span>
        </div>
        <div className="project-header__actions">
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={startEditing}
            disabled={busy || editing}
          >
            Editar
          </button>
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={() => void toggleArchive()}
            disabled={busy}
          >
            {project.status === "archived" ? "Reactivar" : "Archivar"}
          </button>
          <button
            type="button"
            className="button button--danger button--small"
            onClick={() => void remove()}
            disabled={busy}
          >
            Eliminar proyecto
          </button>
        </div>
      </div>

      {editing ? (
        <form className="form project-header__form" onSubmit={submit}>
          <label className="field">
            <span>Nombre</span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={200}
              required
            />
          </label>
          <label className="field">
            <span>Descripcion</span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              maxLength={2000}
            />
          </label>
          <label className="field">
            <span>Disciplinas (separadas por coma)</span>
            <input value={disciplines} onChange={(event) => setDisciplines(event.target.value)} />
          </label>
          <div className="project-header__actions">
            <button type="submit" className="button button--primary button--small" disabled={busy}>
              {busy ? "Guardando…" : "Guardar cambios"}
            </button>
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={() => setEditing(false)}
              disabled={busy}
            >
              Cancelar
            </button>
          </div>
        </form>
      ) : null}
    </section>
  );
}
