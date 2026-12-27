import { type KeyboardEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  api,
  auditFiltersToQuery,
  describeApiError,
  DOCS_URL,
  reportFiltersToQuery,
  taskFiltersToQuery,
} from "./api";
import { AiStatusBadge } from "./components/AiStatusBadge";
import { AuditView } from "./components/AuditView";
import { ChatPanel } from "./components/ChatPanel";
import { FileWorkspace } from "./components/FileWorkspace";
import { Notice, type NoticeKind } from "./components/Notice";
import { ProjectHeader } from "./components/ProjectHeader";
import { ProjectSidebar } from "./components/ProjectSidebar";
import { ReportsView } from "./components/ReportsView";
import { plural } from "./format";
import type {
  AIStatus,
  Analysis,
  AuditEvent,
  AuditFilterValues,
  CreateProjectPayload,
  FileVersion,
  Project,
  Report,
  ReportFilterValues,
  StoredFile,
  TaskFilterValues,
  TaskListItem,
  UpdateProjectPayload,
} from "./types";

type TabId = "workspace" | "reports" | "audit" | "assistant";
const TAB_IDS: TabId[] = ["workspace", "reports", "audit", "assistant"];
const ACTIVE_ANALYSIS_STATUSES = new Set(["pending", "running", "cancelling"]);
const ANALYSIS_POLL_MS = 400;
const ANALYSIS_POLL_TIMEOUT_MS = 180_000;

const DEFAULT_TASK_FILTERS: TaskFilterValues = {
  status: "",
  created_from: "",
  created_to: "",
};
const DEFAULT_REPORT_FILTERS: ReportFilterValues = {
  q: "",
  created_from: "",
  created_to: "",
};
const DEFAULT_AUDIT_FILTERS: AuditFilterValues = {
  action: "",
  created_from: "",
  created_to: "",
};

function matchesProjectFilters(
  project: Project,
  query: string,
  status: "" | "active" | "archived",
): boolean {
  if (status !== "" && project.status !== status) {
    return false;
  }
  const needle = query.trim().toLowerCase();
  if (!needle) {
    return true;
  }
  return `${project.name} ${project.description}`.toLowerCase().includes(needle);
}

function isActiveAnalysis(status: string): boolean {
  return ACTIVE_ANALYSIS_STATUSES.has(status);
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

interface AppNotice {
  kind: NoticeKind;
  title?: string;
  message: string;
}

export function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectsTotal, setProjectsTotal] = useState(0);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [projectQuery, setProjectQuery] = useState("");
  const [projectStatus, setProjectStatus] = useState<"" | "active" | "archived">("");
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);

  const [files, setFiles] = useState<StoredFile[]>([]);
  const [fileVersions, setFileVersions] = useState<FileVersion[]>([]);
  const [versionsLoading, setVersionsLoading] = useState(false);
  const [versionsRefresh, setVersionsRefresh] = useState(0);
  const [tasks, setTasks] = useState<TaskListItem[]>([]);
  const [tasksTotal, setTasksTotal] = useState(0);
  const [reports, setReports] = useState<Report[]>([]);
  const [reportsTotal, setReportsTotal] = useState(0);
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [auditTotal, setAuditTotal] = useState(0);
  const [auditLoading, setAuditLoading] = useState(false);
  const [activityLoading, setActivityLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState<"tasks" | "reports" | "audit" | null>(null);
  const [taskFilters, setTaskFilters] = useState<TaskFilterValues>({ ...DEFAULT_TASK_FILTERS });
  const [reportFilters, setReportFilters] = useState<ReportFilterValues>({
    ...DEFAULT_REPORT_FILTERS,
  });
  const [auditFilters, setAuditFilters] = useState<AuditFilterValues>({
    ...DEFAULT_AUDIT_FILTERS,
  });

  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [selectedFileId, setSelectedFileId] = useState<string | null>(null);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [aiStatusError, setAiStatusError] = useState<string | null>(null);
  const [notice, setNotice] = useState<AppNotice | null>(null);
  const [diagnosticCopied, setDiagnosticCopied] = useState(false);
  const [tab, setTab] = useState<TabId>("workspace");
  const analysisRunRef = useRef(0);
  const pendingDemoTaskRef = useRef<{
    projectId: string;
    taskId: string;
    reused: boolean;
  } | null>(null);
  const taskFiltersRef = useRef<TaskFilterValues>({ ...DEFAULT_TASK_FILTERS });
  const reportFiltersRef = useRef<ReportFilterValues>({ ...DEFAULT_REPORT_FILTERS });
  const auditFiltersRef = useRef<AuditFilterValues>({ ...DEFAULT_AUDIT_FILTERS });
  const tasksFilterRunRef = useRef(0);
  const reportsFilterRunRef = useRef(0);
  const auditsFilterRunRef = useRef(0);
  const projectSearchTimer = useRef<number | null>(null);
  const projectsRunRef = useRef(0);
  const reportSearchTimer = useRef<number | null>(null);

  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId) ?? null,
    [projects, selectedProjectId],
  );

  const showError = useCallback((error: unknown, title = "No se pudo completar la operacion") => {
    setNotice({ kind: "error", title, message: describeApiError(error) });
  }, []);

  const refreshAIStatus = useCallback(async () => {
    try {
      const status = await api.aiStatus();
      setAiStatus(status);
      setAiStatusError(null);
    } catch (error) {
      setAiStatus(null);
      setAiStatusError(describeApiError(error));
    }
  }, []);

  useEffect(() => {
    return () => {
      analysisRunRef.current += 1;
      if (projectSearchTimer.current !== null) {
        window.clearTimeout(projectSearchTimer.current);
      }
      if (reportSearchTimer.current !== null) {
        window.clearTimeout(reportSearchTimer.current);
      }
    };
  }, []);

  const loadProjects = useCallback(
    async (query: string, status: "" | "active" | "archived") => {
      const runId = ++projectsRunRef.current;
      try {
        const result = await api.listProjects(50, {
          q: query,
          status: status || undefined,
        });
        if (runId !== projectsRunRef.current) {
          return;
        }
        setProjects(result.items);
        setProjectsTotal(result.total);
        setSelectedProjectId((current) =>
          current && result.items.some((item) => item.id === current)
            ? current
            : (result.items[0]?.id ?? null),
        );
      } catch (error) {
        if (runId === projectsRunRef.current) {
          showError(error, "No se pudieron cargar los proyectos");
        }
      } finally {
        if (runId === projectsRunRef.current) {
          setProjectsLoading(false);
        }
      }
    },
    [showError],
  );

  useEffect(() => {
    let active = true;
    const load = async () => {
      const runId = ++projectsRunRef.current;
      const [statusResult, projectsResult] = await Promise.allSettled([
        api.aiStatus(),
        api.listProjects(),
      ]);
      if (!active) {
        return;
      }
      if (statusResult.status === "fulfilled") {
        setAiStatus(statusResult.value);
      } else {
        setAiStatusError(describeApiError(statusResult.reason));
      }
      if (projectsResult.status === "fulfilled") {
        if (runId === projectsRunRef.current) {
          setProjects(projectsResult.value.items);
          setProjectsTotal(projectsResult.value.total);
          setSelectedProjectId((current) => current ?? projectsResult.value.items[0]?.id ?? null);
        }
      } else {
        showError(projectsResult.reason, "No se pudieron cargar los proyectos");
      }
      if (runId === projectsRunRef.current) {
        setProjectsLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [showError]);

  const changeProjectQuery = (value: string) => {
    setProjectQuery(value);
    if (projectSearchTimer.current !== null) {
      window.clearTimeout(projectSearchTimer.current);
      projectSearchTimer.current = null;
    }
    if (value.trim() === "") {
      void loadProjects("", projectStatus);
      return;
    }
    projectSearchTimer.current = window.setTimeout(() => {
      void loadProjects(value, projectStatus);
    }, 250);
  };

  const changeProjectStatus = (value: "" | "active" | "archived") => {
    setProjectStatus(value);
    if (projectSearchTimer.current !== null) {
      window.clearTimeout(projectSearchTimer.current);
      projectSearchTimer.current = null;
    }
    void loadProjects(projectQuery, value);
  };

  const clearProjectFilters = () => {
    setProjectQuery("");
    setProjectStatus("");
    if (projectSearchTimer.current !== null) {
      window.clearTimeout(projectSearchTimer.current);
      projectSearchTimer.current = null;
    }
    void loadProjects("", "");
  };

  const refreshActivity = useCallback(
    async (projectId: string) => {
      setActivityLoading(true);
      const tasksRun = tasksFilterRunRef.current;
      const reportsRun = reportsFilterRunRef.current;
      try {
        const [filesResult, tasksResult, reportsResult] = await Promise.all([
          api.listFiles(projectId),
          api.listTasks(projectId, 20, 0, taskFiltersToQuery(taskFiltersRef.current)),
          api.listReports(projectId, 20, 0, reportFiltersToQuery(reportFiltersRef.current)),
        ]);
        setFiles(filesResult.items);
        if (tasksRun === tasksFilterRunRef.current) {
          setTasks(tasksResult.items);
          setTasksTotal(tasksResult.total);
        }
        if (reportsRun === reportsFilterRunRef.current) {
          setReports(reportsResult.items);
          setReportsTotal(reportsResult.total);
        }
      } catch (error) {
        showError(error, "No se pudo cargar la actividad del proyecto");
      } finally {
        setActivityLoading(false);
      }
    },
    [showError],
  );

  const loadMoreTasks = useCallback(async () => {
    if (!selectedProjectId || loadingMore) {
      return;
    }
    setLoadingMore("tasks");
    try {
      const page = await api.listTasks(
        selectedProjectId,
        20,
        tasks.length,
        taskFiltersToQuery(taskFiltersRef.current),
      );
      setTasks((current) => {
        const known = new Set(current.map((task) => task.task_id));
        return [...current, ...page.items.filter((task) => !known.has(task.task_id))];
      });
      setTasksTotal(page.total);
    } catch (error) {
      showError(error, "No se pudo cargar mas historial de analisis");
    } finally {
      setLoadingMore(null);
    }
  }, [selectedProjectId, loadingMore, tasks.length, showError]);

  const loadMoreReports = useCallback(async () => {
    if (!selectedProjectId || loadingMore) {
      return;
    }
    setLoadingMore("reports");
    try {
      const page = await api.listReports(
        selectedProjectId,
        20,
        reports.length,
        reportFiltersToQuery(reportFiltersRef.current),
      );
      setReports((current) => {
        const known = new Set(current.map((report) => report.id));
        return [...current, ...page.items.filter((report) => !known.has(report.id))];
      });
      setReportsTotal(page.total);
    } catch (error) {
      showError(error, "No se pudieron cargar mas reportes");
    } finally {
      setLoadingMore(null);
    }
  }, [selectedProjectId, loadingMore, reports.length, showError]);

  const refreshAudit = useCallback(
    async (projectId: string) => {
      const runId = ++auditsFilterRunRef.current;
      setAuditLoading(true);
      try {
        const page = await api.listAudit(
          projectId,
          20,
          0,
          auditFiltersToQuery(auditFiltersRef.current),
        );
        if (runId !== auditsFilterRunRef.current) {
          return;
        }
        setAuditEvents(page.items);
        setAuditTotal(page.total);
      } catch (error) {
        if (runId === auditsFilterRunRef.current) {
          showError(error, "No se pudo cargar la auditoria del proyecto");
        }
      } finally {
        if (runId === auditsFilterRunRef.current) {
          setAuditLoading(false);
        }
      }
    },
    [showError],
  );

  const loadMoreAudit = useCallback(async () => {
    if (!selectedProjectId || loadingMore) {
      return;
    }
    setLoadingMore("audit");
    try {
      const page = await api.listAudit(
        selectedProjectId,
        20,
        auditEvents.length,
        auditFiltersToQuery(auditFiltersRef.current),
      );
      setAuditEvents((current) => {
        const known = new Set(current.map((event) => event.id));
        return [...current, ...page.items.filter((event) => !known.has(event.id))];
      });
      setAuditTotal(page.total);
    } catch (error) {
      showError(error, "No se pudieron cargar mas eventos de auditoria");
    } finally {
      setLoadingMore(null);
    }
  }, [selectedProjectId, loadingMore, auditEvents.length, showError]);

  const applyTaskFilters = useCallback(
    async (next: TaskFilterValues) => {
      taskFiltersRef.current = next;
      setTaskFilters(next);
      if (!selectedProjectId) {
        return;
      }
      const runId = ++tasksFilterRunRef.current;
      try {
        const page = await api.listTasks(selectedProjectId, 20, 0, taskFiltersToQuery(next));
        if (runId !== tasksFilterRunRef.current) {
          return;
        }
        setTasks(page.items);
        setTasksTotal(page.total);
      } catch (error) {
        if (runId === tasksFilterRunRef.current) {
          showError(error, "No se pudo filtrar el historial de analisis");
        }
      }
    },
    [selectedProjectId, showError],
  );

  const applyReportFilters = useCallback(
    async (next: ReportFilterValues) => {
      reportFiltersRef.current = next;
      setReportFilters(next);
      if (!selectedProjectId) {
        return;
      }
      const runId = ++reportsFilterRunRef.current;
      try {
        const page = await api.listReports(selectedProjectId, 20, 0, reportFiltersToQuery(next));
        if (runId !== reportsFilterRunRef.current) {
          return;
        }
        setReports(page.items);
        setReportsTotal(page.total);
      } catch (error) {
        if (runId === reportsFilterRunRef.current) {
          showError(error, "No se pudieron filtrar los reportes");
        }
      }
    },
    [selectedProjectId, showError],
  );

  const changeReportFilters = (next: ReportFilterValues) => {
    const previous = reportFiltersRef.current;
    reportFiltersRef.current = next;
    setReportFilters(next);
    if (reportSearchTimer.current !== null) {
      window.clearTimeout(reportSearchTimer.current);
      reportSearchTimer.current = null;
    }
    if (next.q !== previous.q && next.q.trim() !== "") {
      reportSearchTimer.current = window.setTimeout(() => {
        void applyReportFilters(next);
      }, 250);
      return;
    }
    void applyReportFilters(next);
  };

  const applyAuditFilters = useCallback(
    async (next: AuditFilterValues) => {
      auditFiltersRef.current = next;
      setAuditFilters(next);
      if (!selectedProjectId) {
        return;
      }
      const runId = ++auditsFilterRunRef.current;
      setAuditLoading(true);
      try {
        const page = await api.listAudit(selectedProjectId, 20, 0, auditFiltersToQuery(next));
        if (runId !== auditsFilterRunRef.current) {
          return;
        }
        setAuditEvents(page.items);
        setAuditTotal(page.total);
      } catch (error) {
        if (runId === auditsFilterRunRef.current) {
          showError(error, "No se pudo filtrar la auditoria");
        }
      } finally {
        if (runId === auditsFilterRunRef.current) {
          setAuditLoading(false);
        }
      }
    },
    [selectedProjectId, showError],
  );

  const waitForAnalysis = useCallback(async (initial: Analysis, runId: number) => {
    let current = initial;
    const deadline = Date.now() + ANALYSIS_POLL_TIMEOUT_MS;
    while (isActiveAnalysis(current.status)) {
      if (runId !== analysisRunRef.current) {
        return null;
      }
      if (Date.now() > deadline) {
        throw new Error("El analisis tardo mas de lo esperado. Revise el estado en el historial.");
      }
      await delay(ANALYSIS_POLL_MS);
      if (runId !== analysisRunRef.current) {
        return null;
      }
      current = await api.getTask(current.task_id);
      if (runId !== analysisRunRef.current) {
        return null;
      }
      setAnalysis(current);
    }
    return current;
  }, []);

  const loadDemoTask = useCallback(
    async (projectId: string, taskId: string, reused: boolean) => {
      const runId = ++analysisRunRef.current;
      setAnalysisLoading(true);
      setActiveTaskId(taskId);
      setTab("workspace");
      try {
        const initial = await api.getTask(taskId);
        if (runId !== analysisRunRef.current) {
          return;
        }
        setAnalysis(initial);
        setSelectedFileId(initial.file_id);
        const result = await waitForAnalysis(initial, runId);
        if (!result) {
          return;
        }
        setAnalysis(result);
        setActiveTaskId(result.task_id);
        await refreshActivity(projectId);
        if (result.status === "failed") {
          setNotice({
            kind: "error",
            title: "El analisis de ejemplo fallo",
            message:
              typeof result.error?.message === "string"
                ? result.error.message
                : "Revise las advertencias del analisis.",
          });
        } else {
          setNotice({
            kind: "success",
            title: reused ? "Proyecto de ejemplo abierto" : "Proyecto de ejemplo listo",
            message: `FX-01 (5 x 4 m): ${result.summary.valid} ${plural(
              result.summary.valid,
              "area valida",
              "areas validas",
            )} de ${result.summary.detected} ${plural(
              result.summary.detected,
              "polilinea",
              "polilineas",
            )}.`,
          });
        }
      } catch (error) {
        if (runId === analysisRunRef.current) {
          showError(error, "No se pudo cargar el analisis de ejemplo");
        }
      } finally {
        if (runId === analysisRunRef.current) {
          setAnalysisLoading(false);
        }
      }
    },
    [refreshActivity, showError, waitForAnalysis],
  );

  // Al cambiar de proyecto se reinicia deliberadamente el estado de la vista
  // y se recarga la actividad desde la API.
  /* eslint-disable react-hooks/set-state-in-effect -- reinicio de estado al cambiar de proyecto */
  useEffect(() => {
    analysisRunRef.current += 1;
    setAnalysisLoading(false);
    setUploading(false);
    tasksFilterRunRef.current += 1;
    reportsFilterRunRef.current += 1;
    auditsFilterRunRef.current += 1;
    if (reportSearchTimer.current !== null) {
      window.clearTimeout(reportSearchTimer.current);
      reportSearchTimer.current = null;
    }
    const defaultTask = { ...DEFAULT_TASK_FILTERS };
    taskFiltersRef.current = defaultTask;
    setTaskFilters(defaultTask);
    const defaultReport = { ...DEFAULT_REPORT_FILTERS };
    reportFiltersRef.current = defaultReport;
    setReportFilters(defaultReport);
    const defaultAudit = { ...DEFAULT_AUDIT_FILTERS };
    auditFiltersRef.current = defaultAudit;
    setAuditFilters(defaultAudit);
    if (!selectedProjectId) {
      setFiles([]);
      setTasks([]);
      setTasksTotal(0);
      setReports([]);
      setReportsTotal(0);
      setAuditEvents([]);
      setAuditTotal(0);
      setLoadingMore(null);
      setAnalysis(null);
      setActiveTaskId(null);
      setSelectedFileId(null);
      return;
    }
    setLoadingMore(null);
    setAuditEvents([]);
    setAuditTotal(0);
    setAnalysis(null);
    setActiveTaskId(null);
    setSelectedFileId(null);
    setTab("workspace");
    void refreshActivity(selectedProjectId);
    const pendingDemo = pendingDemoTaskRef.current;
    if (pendingDemo && pendingDemo.projectId === selectedProjectId) {
      pendingDemoTaskRef.current = null;
      void loadDemoTask(pendingDemo.projectId, pendingDemo.taskId, pendingDemo.reused);
    }
  }, [selectedProjectId, refreshActivity, loadDemoTask]);
  /* eslint-enable react-hooks/set-state-in-effect */

  /* eslint-disable react-hooks/set-state-in-effect -- carga de auditoria al abrir la pestana */
  useEffect(() => {
    if (tab === "audit" && selectedProjectId) {
      void refreshAudit(selectedProjectId);
    }
  }, [tab, selectedProjectId, refreshAudit]);
  /* eslint-enable react-hooks/set-state-in-effect */

  /* eslint-disable react-hooks/set-state-in-effect -- carga de versiones al seleccionar archivo */
  useEffect(() => {
    if (!selectedFileId) {
      setFileVersions([]);
      setVersionsLoading(false);
      return;
    }
    let active = true;
    setVersionsLoading(true);
    api
      .listFileVersions(selectedFileId)
      .then((result) => {
        if (active) {
          setFileVersions(result.items);
        }
      })
      .catch((error) => {
        if (active) {
          setFileVersions([]);
          showError(error, "No se pudo cargar el historial de versiones");
        }
      })
      .finally(() => {
        if (active) {
          setVersionsLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [selectedFileId, versionsRefresh, showError]);
  /* eslint-enable react-hooks/set-state-in-effect */

  const selectProject = (projectId: string) => {
    setNotice(null);
    setSelectedProjectId(projectId);
  };

  const createProject = async (payload: CreateProjectPayload) => {
    const project = await api.createProject(payload);
    if (!matchesProjectFilters(project, projectQuery, projectStatus)) {
      if (projectSearchTimer.current !== null) {
        window.clearTimeout(projectSearchTimer.current);
        projectSearchTimer.current = null;
      }
      setProjectQuery("");
      setProjectStatus("");
      await loadProjects("", "");
    } else {
      setProjects((current) => [project, ...current.filter((item) => item.id !== project.id)]);
      setProjectsTotal((total) => total + 1);
    }
    setSelectedProjectId(project.id);
    setNotice({
      kind: "success",
      title: "Proyecto creado",
      message: `"${project.name}" esta listo para recibir archivos DXF.`,
    });
  };

  const createDemoProject = async () => {
    if (demoLoading) {
      return;
    }
    setDemoLoading(true);
    setNotice(null);
    try {
      const demo = await api.createDemoProject();
      const exists = projects.some((item) => item.id === demo.project.id);
      if (!matchesProjectFilters(demo.project, projectQuery, projectStatus)) {
        if (projectSearchTimer.current !== null) {
          window.clearTimeout(projectSearchTimer.current);
          projectSearchTimer.current = null;
        }
        setProjectQuery("");
        setProjectStatus("");
        await loadProjects("", "");
      } else {
        setProjects((current) => [
          demo.project,
          ...current.filter((item) => item.id !== demo.project.id),
        ]);
        if (!exists && !demo.reused) {
          setProjectsTotal((total) => total + 1);
        }
      }
      if (selectedProjectId === demo.project.id) {
        await loadDemoTask(demo.project.id, demo.task.task_id, demo.reused);
      } else {
        pendingDemoTaskRef.current = {
          projectId: demo.project.id,
          taskId: demo.task.task_id,
          reused: demo.reused,
        };
        setSelectedProjectId(demo.project.id);
      }
    } catch (error) {
      showError(error, "No se pudo crear el proyecto de ejemplo");
    } finally {
      setDemoLoading(false);
    }
  };

  const updateProject = async (
    projectId: string,
    payload: UpdateProjectPayload,
  ): Promise<boolean> => {
    try {
      const updated = await api.updateProject(projectId, payload);
      const currentProject = projects.find((item) => item.id === projectId) ?? null;
      const visible = matchesProjectFilters(updated, projectQuery, projectStatus);
      setProjects((current) =>
        visible
          ? current.map((item) => (item.id === projectId ? updated : item))
          : current.filter((item) => item.id !== projectId),
      );
      if (currentProject && !visible) {
        setProjectsTotal((total) => Math.max(0, total - 1));
        if (selectedProjectId === projectId) {
          const next = projects.find(
            (item) =>
              item.id !== projectId && matchesProjectFilters(item, projectQuery, projectStatus),
          );
          setSelectedProjectId(next?.id ?? null);
        }
      }
      setNotice({
        kind: "success",
        title: "Proyecto actualizado",
        message:
          updated.status === "archived"
            ? `"${updated.name}" quedo archivado; puede reactivarlo cuando lo necesite.`
            : `"${updated.name}" se actualizo correctamente.`,
      });
      return true;
    } catch (error) {
      showError(error, "No se pudo actualizar el proyecto");
      return false;
    }
  };

  const deleteProject = async (project: Project): Promise<boolean> => {
    try {
      await api.deleteProject(project.id);
      const remaining = projects.filter((item) => item.id !== project.id);
      setProjects(remaining);
      setProjectsTotal((total) => Math.max(0, total - 1));
      if (selectedProjectId === project.id) {
        setSelectedProjectId(remaining[0]?.id ?? null);
      }
      setNotice({
        kind: "success",
        title: "Proyecto eliminado",
        message: `Se elimino "${project.name}" junto con sus archivos locales, analisis y reportes.`,
      });
      return true;
    } catch (error) {
      showError(error, "No se pudo eliminar el proyecto");
      return false;
    }
  };

  const deleteFile = async (file: StoredFile): Promise<boolean> => {
    if (!selectedProjectId) {
      return false;
    }
    try {
      await api.deleteFile(file.id);
      if (analysis?.file_id === file.id) {
        analysisRunRef.current += 1;
        setAnalysis(null);
        setActiveTaskId(null);
        setAnalysisLoading(false);
      }
      if (selectedFileId === file.id) {
        setSelectedFileId(null);
      }
      await refreshActivity(selectedProjectId);
      setNotice({
        kind: "success",
        title: "Archivo eliminado",
        message: `"${file.filename}" se elimino del proyecto; el historial y los reportes se conservaron.`,
      });
      return true;
    } catch (error) {
      showError(error, "No se pudo eliminar el archivo");
      return false;
    }
  };

  const uploadFileVersion = async (fileId: string, file: File): Promise<boolean> => {
    if (!selectedProjectId) {
      return false;
    }
    setNotice(null);
    try {
      const updated = await api.uploadFileVersion(fileId, file);
      await refreshActivity(selectedProjectId);
      setVersionsRefresh((current) => current + 1);
      setNotice({
        kind: "success",
        title: "Nueva version cargada",
        message: `"${updated.filename}" ahora es la version ${updated.version} con SHA-256 ${updated.sha256.slice(0, 12)}…`,
      });
      return true;
    } catch (error) {
      showError(error, "No se pudo cargar la nueva version");
      return false;
    }
  };

  const deleteReport = async (report: Report): Promise<boolean> => {
    if (!selectedProjectId) {
      return false;
    }
    try {
      await api.deleteReport(report.id);
      if (analysis?.report_id === report.id) {
        setAnalysis((current) =>
          current ? { ...current, report_id: null, report_formats: [] } : current,
        );
      }
      await refreshActivity(selectedProjectId);
      setNotice({
        kind: "success",
        title: "Reporte eliminado",
        message: `"${report.title}" y sus archivos de exportacion fueron eliminados.`,
      });
      return true;
    } catch (error) {
      showError(error, "No se pudo eliminar el reporte");
      return false;
    }
  };

  const runAnalysis = useCallback(
    async (projectId: string, fileId: string) => {
      const runId = ++analysisRunRef.current;
      setAnalysisLoading(true);
      setSelectedFileId(fileId);
      setTab("workspace");
      try {
        const initial = await api.analyzeFile(fileId);
        if (runId !== analysisRunRef.current) {
          return;
        }
        setAnalysis(initial);
        setActiveTaskId(initial.task_id);
        await refreshActivity(projectId);
        const result = await waitForAnalysis(initial, runId);
        if (!result) {
          return;
        }
        setAnalysis(result);
        setActiveTaskId(result.task_id);
        if (result.status === "failed") {
          setNotice({
            kind: "error",
            title: "El analisis fallo",
            message:
              typeof result.error?.message === "string"
                ? result.error.message
                : "Revise las advertencias del analisis.",
          });
        } else if (result.status === "cancelled") {
          setNotice({
            kind: "info",
            title: "Analisis cancelado",
            message: "La tarea se detuvo y no se generaron reportes.",
          });
        } else {
          setNotice({
            kind: "success",
            title: "Analisis completado",
            message: `${result.summary.valid} ${plural(
              result.summary.valid,
              "area valida",
              "areas validas",
            )} de ${result.summary.detected} ${plural(
              result.summary.detected,
              "polilinea",
              "polilineas",
            )}.`,
          });
        }
        await refreshActivity(projectId);
      } catch (error) {
        if (runId === analysisRunRef.current) {
          showError(error, "No se pudo analizar el archivo");
        }
      } finally {
        if (runId === analysisRunRef.current) {
          setAnalysisLoading(false);
        }
      }
    },
    [refreshActivity, showError, waitForAnalysis],
  );

  const uploadFile = async (file: File) => {
    if (!selectedProjectId) {
      return;
    }
    setUploading(true);
    setNotice(null);
    try {
      const uploaded = await api.uploadFile(selectedProjectId, file);
      setNotice({
        kind: "success",
        title: "Archivo cargado",
        message: `${uploaded.filename} se guardo con SHA-256 ${uploaded.sha256.slice(0, 12)}…`,
      });
      await refreshActivity(selectedProjectId);
      await runAnalysis(selectedProjectId, uploaded.id);
    } catch (error) {
      showError(error, "No se pudo cargar el archivo");
    } finally {
      setUploading(false);
    }
  };

  const selectFile = (fileId: string) => {
    analysisRunRef.current += 1;
    setAnalysisLoading(false);
    setSelectedFileId(fileId);
    const latestTask = tasks.find((task) => task.file_id === fileId);
    if (latestTask) {
      void selectTask(latestTask.task_id);
    } else {
      setAnalysis(null);
      setActiveTaskId(null);
    }
  };

  const selectTask = async (taskId: string) => {
    const runId = ++analysisRunRef.current;
    setAnalysisLoading(true);
    setActiveTaskId(taskId);
    try {
      const initial = await api.getTask(taskId);
      if (runId !== analysisRunRef.current) {
        return;
      }
      setAnalysis(initial);
      setSelectedFileId(initial.file_id);
      setTab("workspace");
      const result = await waitForAnalysis(initial, runId);
      if (!result) {
        return;
      }
      setAnalysis(result);
      if (isActiveAnalysis(initial.status) && selectedProjectId) {
        await refreshActivity(selectedProjectId);
      }
    } catch (error) {
      if (runId === analysisRunRef.current) {
        showError(error, "No se pudo cargar el analisis");
      }
    } finally {
      if (runId === analysisRunRef.current) {
        setAnalysisLoading(false);
      }
    }
  };

  const cancelAnalysis = useCallback(
    async (taskId: string) => {
      try {
        const result = await api.cancelTask(taskId);
        setAnalysis((current) => (current && current.task_id === taskId ? result : current));
        if (selectedProjectId) {
          await refreshActivity(selectedProjectId);
        }
      } catch (error) {
        showError(error, "No se pudo cancelar el analisis");
      }
    },
    [selectedProjectId, refreshActivity, showError],
  );

  const refreshReports = async () => {
    if (!selectedProjectId) {
      return;
    }
    await refreshActivity(selectedProjectId);
  };

  const diagnosticText = () =>
    [
      "ARQ-AI - diagnostico de interfaz",
      `fecha: ${new Date().toISOString()}`,
      `ubicacion: ${typeof window !== "undefined" ? window.location.href : "sin ubicacion"}`,
      `navegador: ${typeof navigator !== "undefined" ? navigator.userAgent : "sin navegador"}`,
      `vista: ${tab}`,
      `proyecto: ${selectedProject ? `${selectedProject.name} (${selectedProject.id})` : "ninguno"}`,
      `archivo: ${selectedFileId ?? "ninguno"}`,
      `tarea: ${activeTaskId ?? "ninguna"}`,
      `analisis: ${
        analysis
          ? `${analysis.status} · ${analysis.summary.valid}/${analysis.summary.detected} validas · ${analysis.summary.warnings} advertencias`
          : "ninguno"
      }`,
      `ia: ${
        aiStatus
          ? `${aiStatus.provider}/${aiStatus.model} · habilitada=${aiStatus.enabled} · disponible=${aiStatus.available} · modelo=${aiStatus.model_available}${
              aiStatus.error ? ` · error=${aiStatus.error}` : ""
            }`
          : `sin estado${aiStatusError ? ` (${aiStatusError})` : ""}`
      }`,
    ].join("\n");

  const copyDiagnostic = async () => {
    try {
      await navigator.clipboard.writeText(diagnosticText());
      setDiagnosticCopied(true);
    } catch (error) {
      setDiagnosticCopied(false);
      showError(error, "No se pudo copiar el diagnostico");
    }
  };

  const handleTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const currentIndex = TAB_IDS.indexOf(tab);
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (currentIndex + 1) % TAB_IDS.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (currentIndex - 1 + TAB_IDS.length) % TAB_IDS.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = TAB_IDS.length - 1;
    }
    if (nextIndex === null) {
      return;
    }
    event.preventDefault();
    const nextTab = TAB_IDS[nextIndex];
    setTab(nextTab);
    document.getElementById(`tab-${nextTab}`)?.focus();
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <div className="brand__mark" aria-hidden="true">
            A
          </div>
          <div>
            <h1>ARQ-AI</h1>
            <p className="brand__subtitle">
              Prototipo CAD local: DXF, geometria determinista y asistente fundamentado
            </p>
          </div>
        </div>
        <div className="app-header__actions">
          <AiStatusBadge status={aiStatus} error={aiStatusError} />
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={() => void copyDiagnostic()}
            title="Copia un resumen tecnico para soporte, sin datos del DXF"
          >
            {diagnosticCopied ? "Diagnostico copiado" : "Copiar diagnostico"}
          </button>
          <a
            className="button button--ghost button--small"
            href={DOCS_URL}
            target="_blank"
            rel="noreferrer"
          >
            API / Docs
          </a>
        </div>
      </header>

      <div className="disclaimer">
        Los resultados son mediciones geometricas asistidas. No sustituyen la revision de
        arquitectos o ingenieros responsables, no certifican cumplimiento normativo y no modifican
        los archivos originales.
      </div>

      <div className="app-body">
        <ProjectSidebar
          projects={projects}
          total={projectsTotal}
          selectedId={selectedProjectId}
          loading={projectsLoading}
          query={projectQuery}
          status={projectStatus}
          onQueryChange={changeProjectQuery}
          onStatusChange={changeProjectStatus}
          onClearFilters={clearProjectFilters}
          onSelect={selectProject}
          onCreate={createProject}
          onCreateDemo={createDemoProject}
          demoLoading={demoLoading}
        />

        <main className="main">
          {notice ? (
            <Notice kind={notice.kind} title={notice.title} onClose={() => setNotice(null)}>
              {notice.message}
            </Notice>
          ) : null}

          {selectedProject ? (
            <>
              <ProjectHeader
                key={selectedProject.id}
                project={selectedProject}
                fileCount={files.length}
                tasksTotal={tasksTotal}
                reportsTotal={reportsTotal}
                onUpdate={updateProject}
                onDelete={deleteProject}
              />

              <nav className="tabs" role="tablist" aria-label="Secciones del proyecto">
                <button
                  type="button"
                  role="tab"
                  id="tab-workspace"
                  aria-controls="panel-workspace"
                  aria-selected={tab === "workspace"}
                  tabIndex={tab === "workspace" ? 0 : -1}
                  className={`tab${tab === "workspace" ? " tab--active" : ""}`}
                  onClick={() => setTab("workspace")}
                  onKeyDown={handleTabKeyDown}
                >
                  Archivos y analisis
                </button>
                <button
                  type="button"
                  role="tab"
                  id="tab-reports"
                  aria-controls="panel-reports"
                  aria-selected={tab === "reports"}
                  tabIndex={tab === "reports" ? 0 : -1}
                  className={`tab${tab === "reports" ? " tab--active" : ""}`}
                  onClick={() => setTab("reports")}
                  onKeyDown={handleTabKeyDown}
                >
                  Reportes <span className="tab__count">{reportsTotal}</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  id="tab-audit"
                  aria-controls="panel-audit"
                  aria-selected={tab === "audit"}
                  tabIndex={tab === "audit" ? 0 : -1}
                  className={`tab${tab === "audit" ? " tab--active" : ""}`}
                  onClick={() => setTab("audit")}
                  onKeyDown={handleTabKeyDown}
                >
                  Auditoria
                </button>
                <button
                  type="button"
                  role="tab"
                  id="tab-assistant"
                  aria-controls="panel-assistant"
                  aria-selected={tab === "assistant"}
                  tabIndex={tab === "assistant" ? 0 : -1}
                  className={`tab${tab === "assistant" ? " tab--active" : ""}`}
                  onClick={() => setTab("assistant")}
                  onKeyDown={handleTabKeyDown}
                >
                  Asistente
                </button>
              </nav>

              <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
                {tab === "workspace" ? (
                  <FileWorkspace
                    key={selectedProjectId ?? "none"}
                    files={files}
                    selectedFileId={selectedFileId}
                    versions={fileVersions}
                    versionsLoading={versionsLoading}
                    analysis={analysis}
                    analysisLoading={analysisLoading}
                    uploading={uploading}
                    tasks={tasks}
                    tasksTotal={tasksTotal}
                    loadingMoreTasks={loadingMore === "tasks"}
                    taskFilters={taskFilters}
                    activeTaskId={activeTaskId}
                    onTaskFiltersChange={(next) => void applyTaskFilters(next)}
                    onLoadMoreTasks={loadMoreTasks}
                    onUpload={uploadFile}
                    onUploadVersion={uploadFileVersion}
                    onSelectFile={selectFile}
                    onDeleteFile={deleteFile}
                    onAnalyze={(fileId) => runAnalysis(selectedProject.id, fileId)}
                    onCancelAnalysis={cancelAnalysis}
                    onSelectTask={selectTask}
                    onOpenReports={() => setTab("reports")}
                  />
                ) : null}

                {tab === "reports" ? (
                  <ReportsView
                    reports={reports}
                    reportsTotal={reportsTotal}
                    loading={activityLoading}
                    loadingMore={loadingMore === "reports"}
                    filters={reportFilters}
                    onFiltersChange={changeReportFilters}
                    onLoadMore={loadMoreReports}
                    onRefresh={() => void refreshReports()}
                    onDeleteReport={deleteReport}
                  />
                ) : null}

                {tab === "audit" ? (
                  <AuditView
                    events={auditEvents}
                    total={auditTotal}
                    loading={auditLoading}
                    loadingMore={loadingMore === "audit"}
                    filters={auditFilters}
                    onFiltersChange={(next) => void applyAuditFilters(next)}
                    onLoadMore={loadMoreAudit}
                    onRefresh={() =>
                      selectedProjectId ? void refreshAudit(selectedProjectId) : undefined
                    }
                  />
                ) : null}

                {tab === "assistant" ? (
                  <ChatPanel
                    key={selectedProject.id}
                    project={selectedProject}
                    tasks={tasks}
                    reports={reports}
                    aiStatus={aiStatus}
                    onRefreshAIStatus={() => void refreshAIStatus()}
                  />
                ) : null}
              </div>
            </>
          ) : (
            <div className="empty empty--hero">
              <h2>Comience con un proyecto</h2>
              <p className="muted">
                Cree un proyecto, cargue un plano DXF y ARQ-AI calculara areas y perimetros con
                codigo determinista. Luego podra generar reportes y consultar al asistente local.
              </p>
              <ol className="steps">
                <li>Crear proyecto en el panel izquierdo.</li>
                <li>Cargar un DXF ASCII (unidades declaradas en el dibujo).</li>
                <li>Revisar areas, advertencias e inventario.</li>
                <li>Descargar CSV/Excel y preguntar al asistente.</li>
              </ol>
              <div className="empty__actions">
                <button
                  type="button"
                  className="button button--primary"
                  onClick={() => void createDemoProject()}
                  disabled={demoLoading}
                >
                  {demoLoading ? "Preparando ejemplo…" : "Crear proyecto de ejemplo (FX-01)"}
                </button>
              </div>
            </div>
          )}
        </main>
      </div>

      <footer className="app-footer">
        <span>ARQ-AI · prototipo local · Fase 1 (Dia 10)</span>
        <span>Datos en este equipo · Ollama local · sin telemetria</span>
      </footer>
    </div>
  );
}
