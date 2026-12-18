import { type FormEvent, useState } from "react";

import { describeApiError } from "../api";
import { formatDate } from "../format";
import type { CreateProjectPayload, Project } from "../types";
import { Notice } from "./Notice";

interface ProjectSidebarProps {
  projects: Project[];
  selectedId: string | null;
  loading: boolean;
  onSelect: (projectId: string) => void;
  onCreate: (payload: CreateProjectPayload) => Promise<void>;
}

export function ProjectSidebar({
  projects,
  selectedId,
  loading,
  onSelect,
  onCreate,
}: ProjectSidebarProps) {
  const [formOpen, setFormOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [disciplines, setDisciplines] = useState("ARQUITECTURA");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanName = name.trim();
    if (!cleanName) {
      setError("El nombre del proyecto es obligatorio.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await onCreate({
        name: cleanName,
        description: description.trim(),
        disciplines: disciplines
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setName("");
      setDescription("");
      setDisciplines("ARQUITECTURA");
      setFormOpen(false);
    } catch (caught) {
      setError(describeApiError(caught));
    } finally {
      setSaving(false);
    }
  };

  return (
    <aside className="sidebar" aria-label="Proyectos">
      <div className="sidebar__heading">
        <div>
          <h2>Proyectos</h2>
          <p className="muted">{projects.length} en este equipo</p>
        </div>
        <button
          type="button"
          className="button button--primary button--small"
          onClick={() => setFormOpen((open) => !open)}
          aria-expanded={formOpen}
        >
          {formOpen ? "Cancelar" : "Nuevo proyecto"}
        </button>
      </div>

      {formOpen ? (
        <form className="card form" onSubmit={submit}>
          <label className="field">
            <span>Nombre</span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={200}
              placeholder="Vivienda unifamiliar"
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
              placeholder="Proyecto academico de diseno"
            />
          </label>
          <label className="field">
            <span>Disciplinas (separadas por coma)</span>
            <input
              value={disciplines}
              onChange={(event) => setDisciplines(event.target.value)}
              placeholder="ARQUITECTURA, ELECTRICAS"
            />
          </label>
          {error ? (
            <Notice kind="error" onClose={() => setError(null)}>
              {error}
            </Notice>
          ) : null}
          <button type="submit" className="button button--primary" disabled={saving}>
            {saving ? "Creando…" : "Crear proyecto"}
          </button>
        </form>
      ) : null}

      {loading ? <p className="muted">Cargando proyectos…</p> : null}

      {!loading && projects.length === 0 && !formOpen ? (
        <div className="empty empty--compact">
          <p>No hay proyectos todavia.</p>
          <p className="muted">Cree uno para cargar y analizar un DXF.</p>
        </div>
      ) : null}

      <ul className="project-list">
        {projects.map((project) => {
          const selected = project.id === selectedId;
          return (
            <li key={project.id}>
              <button
                type="button"
                className={`project-item${selected ? " project-item--active" : ""}`}
                onClick={() => onSelect(project.id)}
                aria-current={selected ? "true" : undefined}
              >
                <span className="project-item__name">{project.name}</span>
                <span className="project-item__meta">
                  {formatDate(project.created_at)}
                  {project.status === "archived" ? (
                    <>
                      {" "}
                      · <span className="pill pill--warning">Archivado</span>
                    </>
                  ) : null}
                </span>
                {project.disciplines.length > 0 ? (
                  <span className="project-item__tags">
                    {project.disciplines.map((discipline) => (
                      <span className="tag" key={discipline}>
                        {discipline}
                      </span>
                    ))}
                  </span>
                ) : null}
              </button>
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
