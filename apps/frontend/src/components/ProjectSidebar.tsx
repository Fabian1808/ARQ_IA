import { type FormEvent, useState } from "react";

import { describeApiError } from "../api";
import { formatDate } from "../format";
import type { CreateProjectPayload, Project } from "../types";
import { Notice } from "./Notice";

interface ProjectSidebarProps {
  projects: Project[];
  total: number;
  selectedId: string | null;
  loading: boolean;
  query: string;
  status: "" | "active" | "archived";
  onQueryChange: (value: string) => void;
  onStatusChange: (value: "" | "active" | "archived") => void;
  onClearFilters: () => void;
  onSelect: (projectId: string) => void;
  onCreate: (payload: CreateProjectPayload) => Promise<void>;
  onCreateDemo: () => Promise<void>;
  demoLoading: boolean;
}

export function ProjectSidebar({
  projects,
  total,
  selectedId,
  loading,
  query,
  status,
  onQueryChange,
  onStatusChange,
  onClearFilters,
  onSelect,
  onCreate,
  onCreateDemo,
  demoLoading,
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

  const filtersActive = query.trim() !== "" || status !== "";

  return (
    <aside className="sidebar" aria-label="Proyectos">
      <div className="sidebar__heading">
        <div>
          <h2>Proyectos</h2>
          <p className="muted">
            {filtersActive
              ? `${total} ${total === 1 ? "coincidencia" : "coincidencias"}`
              : `${total} en este equipo`}
          </p>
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

      <div className="sidebar__filters">
        <label className="field">
          <span>Buscar</span>
          <input
            type="search"
            value={query}
            onChange={(event) => onQueryChange(event.target.value)}
            maxLength={100}
            placeholder="Nombre o descripcion"
            aria-label="Buscar proyectos"
          />
        </label>
        <label className="field">
          <span>Estado</span>
          <select
            value={status}
            onChange={(event) => onStatusChange(event.target.value as "" | "active" | "archived")}
            aria-label="Estado del proyecto"
          >
            <option value="">Todos los estados</option>
            <option value="active">Activos</option>
            <option value="archived">Archivados</option>
          </select>
        </label>
        {filtersActive ? (
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={onClearFilters}
          >
            Limpiar filtros
          </button>
        ) : null}
      </div>

      {loading ? <p className="muted">Cargando proyectos…</p> : null}

      {!loading && projects.length === 0 && !formOpen ? (
        <div className="empty empty--compact">
          {filtersActive ? (
            <>
              <p>No hay proyectos que coincidan con el filtro.</p>
              <p className="muted">Pruebe con otro texto o estado.</p>
            </>
          ) : (
            <>
              <p>No hay proyectos todavia.</p>
              <p className="muted">Cree uno para cargar y analizar un DXF.</p>
              <button
                type="button"
                className="button button--ghost button--small"
                onClick={() => void onCreateDemo()}
                disabled={demoLoading}
              >
                {demoLoading ? "Preparando ejemplo…" : "Crear proyecto de ejemplo"}
              </button>
            </>
          )}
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
