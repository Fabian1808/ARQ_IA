import { type FormEvent, useEffect, useMemo, useState } from "react";

import { api, describeApiError } from "../api";
import { formatDate, formatNumber, plural, statusLabel, unitSymbol } from "../format";
import type { AIStatus, ChatHistoryItem, ChatReply, Project, Report, TaskListItem } from "../types";
import { Notice } from "./Notice";

const CHAT_STORAGE_PREFIX = "arqai:chat:";
const NEW_CONVERSATION = "__new__";

function storageKey(projectId: string): string {
  return `${CHAT_STORAGE_PREFIX}${projectId}`;
}

function readStoredConversation(projectId: string): string | null {
  try {
    return window.localStorage.getItem(storageKey(projectId));
  } catch {
    return null;
  }
}

function storeConversation(projectId: string, value: string): void {
  try {
    window.localStorage.setItem(storageKey(projectId), value);
  } catch {
    // El almacenamiento local es opcional; la conversacion sigue en el backend.
  }
}

function historyToUiMessages(items: ChatHistoryItem[]): UiMessage[] {
  const messages: UiMessage[] = [];
  for (const item of items) {
    if (item.role !== "user" && item.role !== "assistant") {
      continue;
    }
    messages.push({
      id: `hist-${item.id}`,
      role: item.role,
      content: item.content,
    });
  }
  return messages;
}

interface ChatPanelProps {
  project: Project;
  tasks: TaskListItem[];
  reports: Report[];
  aiStatus: AIStatus | null;
  onRefreshAIStatus: () => void;
}

interface UiMessage {
  id: string;
  role: "user" | "assistant" | "error";
  content: string;
  reply?: ChatReply;
}

let messageCounter = 0;
function nextMessageId(): string {
  messageCounter += 1;
  return `msg-${messageCounter}`;
}

const SUGGESTIONS = [
  "¿Que areas se calcularon y cuales no puedo concluir?",
  "Explica las advertencias del analisis.",
  "¿Que datos faltan para interpretar el plano?",
];

export function ChatPanel({
  project,
  tasks,
  reports,
  aiStatus,
  onRefreshAIStatus,
}: ChatPanelProps) {
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | undefined>(undefined);
  const [contextValue, setContextValue] = useState("auto");
  const [includeContext, setIncludeContext] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedSetup, setCopiedSetup] = useState(false);

  useEffect(() => {
    let active = true;
    const loadHistory = async () => {
      const stored = readStoredConversation(project.id);
      if (stored === NEW_CONVERSATION) {
        return;
      }
      try {
        const history = await api.chatHistory(project.id, stored ?? undefined);
        if (!active) {
          return;
        }
        let items = history.items;
        let activeConversation = stored ?? null;
        if (!stored) {
          const latest = [...items].reverse().find((item) => item.conversation_id);
          if (latest) {
            activeConversation = latest.conversation_id;
            items = items.filter((item) => item.conversation_id === activeConversation);
          }
        }
        const restored = historyToUiMessages(items);
        if (activeConversation) {
          setConversationId(activeConversation);
          storeConversation(project.id, activeConversation);
        }
        if (restored.length > 0) {
          setMessages((current) => (current.length === 0 ? restored : current));
        }
      } catch {
        // El historial es opcional: si falla, el chat sigue operativo en blanco.
      }
    };
    void loadHistory();
    return () => {
      active = false;
    };
  }, [project.id]);

  const startNewConversation = () => {
    setMessages([]);
    setConversationId(undefined);
    setError(null);
    setInput("");
    storeConversation(project.id, NEW_CONVERSATION);
  };

  const aiBlocked = Boolean(
    aiStatus && (!aiStatus.enabled || !aiStatus.available || !aiStatus.model_available),
  );

  const setupCommands = aiStatus
    ? [
        ...(aiStatus.available ? [] : ["ollama serve"]),
        ...(aiStatus.model_available ? [] : [`ollama pull ${aiStatus.model}`]),
      ]
    : [];

  const copySetupCommands = async () => {
    try {
      await navigator.clipboard.writeText(setupCommands.join("\n"));
      setCopiedSetup(true);
    } catch {
      setCopiedSetup(false);
    }
  };

  const contextOptions = useMemo(() => {
    const options: Array<{ value: string; label: string }> = [
      { value: "auto", label: "Ultimo analisis completado (automatico)" },
    ];
    for (const task of tasks) {
      if (task.action !== "analyze_dxf") {
        continue;
      }
      options.push({
        value: `task:${task.task_id}`,
        label: `Analisis ${formatDate(task.created_at)} · ${statusLabel(task.status)} · ${
          task.summary.valid
        } ${plural(task.summary.valid, "valida", "validas")}`,
      });
    }
    for (const report of reports) {
      options.push({
        value: `report:${report.id}`,
        label: `Reporte · ${report.title}`,
      });
    }
    return options;
  }, [tasks, reports]);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const message = input.trim();
    if (!message || busy) {
      return;
    }
    setError(null);
    setBusy(true);
    setInput("");
    setMessages((current) => [...current, { id: nextMessageId(), role: "user", content: message }]);

    const payload: Parameters<typeof api.chat>[1] = {
      message,
      conversation_id: conversationId,
      include_analysis_context: includeContext,
      history_limit: 6,
    };
    if (includeContext && contextValue.startsWith("task:")) {
      payload.task_id = contextValue.slice("task:".length);
    }
    if (includeContext && contextValue.startsWith("report:")) {
      payload.report_id = contextValue.slice("report:".length);
    }

    try {
      const reply = await api.chat(project.id, payload);
      setConversationId(reply.conversation_id);
      storeConversation(project.id, reply.conversation_id);
      setMessages((current) => [
        ...current,
        { id: nextMessageId(), role: "assistant", content: reply.reply, reply },
      ]);
      onRefreshAIStatus();
    } catch (caught) {
      const detail = describeApiError(caught);
      setError(detail);
      setMessages((current) => [
        ...current,
        {
          id: nextMessageId(),
          role: "error",
          content:
            "No se pudo obtener respuesta del asistente. " +
            detail +
            " Si usa Ollama, verifique que el servicio este iniciado con 'ollama serve'.",
        },
      ]);
      onRefreshAIStatus();
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="chat" aria-label="Asistente IA">
      <div className="card chat__controls">
        <div className="chat__controls-head">
          <div>
            <h3>Asistente local</h3>
            <p className="muted">
              Recibe solo un resumen verificado del analisis, nunca el DXF completo. No ejecuta
              comandos ni modifica archivos.
            </p>
          </div>
          <div className="chat__head-actions">
            {aiStatus ? (
              <span className={`pill pill--${aiBlocked ? "warning" : "ok"}`}>{aiStatus.model}</span>
            ) : null}
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={startNewConversation}
              disabled={busy || messages.length === 0}
            >
              Nueva conversacion
            </button>
          </div>
        </div>

        <div className="chat__options">
          <label className="field">
            <span>Contexto de analisis</span>
            <select
              value={contextValue}
              onChange={(event) => setContextValue(event.target.value)}
              disabled={!includeContext}
              aria-label="Contexto de analisis"
            >
              {contextOptions.map((option) => (
                <option value={option.value} key={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={includeContext}
              onChange={(event) => setIncludeContext(event.target.checked)}
            />
            <span>Enviar contexto de analisis (recomendado)</span>
          </label>
        </div>

        {!includeContext ? (
          <p className="inline-warning">
            Sin contexto, el asistente solo conoce el nombre y la descripcion del proyecto. No debe
            inventar areas ni unidades.
          </p>
        ) : null}

        {aiStatus && !aiStatus.enabled ? (
          <Notice kind="info" title="Asistente deshabilitado">
            Defina <code>AI_ENABLED=true</code> y reinicie el backend.
          </Notice>
        ) : null}

        {aiStatus && aiStatus.enabled && (!aiStatus.available || !aiStatus.model_available) ? (
          <Notice kind="info" title="Ollama no esta listo">
            <p>
              Inicie Ollama en este equipo y verifique el modelo <code>{aiStatus.model}</code>.
              Estado: {aiStatus.available ? "servicio activo" : "sin conexion"}
              {aiStatus.model_available ? "" : " · modelo no instalado"}.
            </p>
            <ol className="ai-guide__steps">
              {setupCommands.map((command) => (
                <li key={command}>
                  <code>{command}</code>
                </li>
              ))}
            </ol>
            <div className="ai-guide__actions">
              <button
                type="button"
                className="button button--ghost button--small"
                onClick={() => void copySetupCommands()}
              >
                {copiedSetup ? "Comandos copiados" : "Copiar comandos"}
              </button>
              <a
                className="button button--link"
                href="https://ollama.com/download"
                target="_blank"
                rel="noreferrer"
              >
                Descargar Ollama
              </a>
              <button type="button" className="button button--link" onClick={onRefreshAIStatus}>
                Reintentar
              </button>
            </div>
          </Notice>
        ) : null}

        {error ? (
          <Notice kind="error" title="Error del asistente" onClose={() => setError(null)}>
            {error}
          </Notice>
        ) : null}
      </div>

      <div className="card chat__window" aria-live="polite">
        {messages.length === 0 ? (
          <div className="empty">
            <h3>Pregunte sobre el proyecto</h3>
            <p className="muted">
              Ejemplos: areas calculadas, advertencias, inventario o que informacion falta.
            </p>
            <div className="suggestion-row">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  type="button"
                  className="button button--ghost button--small"
                  key={suggestion}
                  onClick={() => setInput(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <ol className="message-list">
            {messages.map((message) => (
              <li
                className={`message message--${message.role}`}
                key={message.id}
                aria-label={
                  message.role === "user"
                    ? "Mensaje del usuario"
                    : message.role === "assistant"
                      ? "Respuesta del asistente"
                      : "Error del asistente"
                }
              >
                <div className="message__content">{message.content}</div>
                {message.reply ? <ReplyMeta reply={message.reply} /> : null}
              </li>
            ))}
            {busy ? (
              <li className="message message--assistant">
                <div className="message__content muted">El asistente esta redactando…</div>
              </li>
            ) : null}
          </ol>
        )}
      </div>

      <form className="chat__form card" onSubmit={submit}>
        <label className="field">
          <span className="sr-only">Pregunta para el asistente</span>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            rows={3}
            maxLength={8000}
            placeholder="Escriba su pregunta tecnica…"
            aria-label="Pregunta para el asistente"
            disabled={busy}
          />
        </label>
        <div className="chat__form-footer">
          <span className="muted">
            {aiStatus ? `Proveedor ${aiStatus.provider} · ${aiStatus.model}` : "Proveedor local"}
          </span>
          <button
            type="submit"
            className="button button--primary"
            disabled={busy || input.trim().length === 0}
          >
            {busy ? "Consultando…" : "Enviar"}
          </button>
        </div>
      </form>
    </section>
  );
}

function ReplyMeta({ reply }: { reply: ChatReply }) {
  const context = reply.context;
  const units = unitSymbol(context.units);
  return (
    <div className="reply-meta">
      <span>
        {reply.provider} · {reply.model} · {(reply.duration_ms / 1000).toFixed(1)} s
      </span>
      <details>
        <summary>Contexto enviado al modelo</summary>
        <ul className="plain-list">
          <li>
            Archivo: <strong>{context.filename ?? "sin archivo"}</strong>
          </li>
          <li>
            Unidades: <strong>{units}</strong>
          </li>
          <li>
            Resumen: {context.summary.valid ?? 0}{" "}
            {plural(context.summary.valid ?? 0, "valida", "validas")} de{" "}
            {context.summary.detected ?? 0}{" "}
            {plural(context.summary.detected ?? 0, "polilinea", "polilineas")} ·{" "}
            {context.warnings_count} {plural(context.warnings_count, "advertencia", "advertencias")}
          </li>
          <li>
            Contexto: {formatNumber(context.context_chars, 0)} caracteres
            {context.truncated ? " (truncado)" : ""}
          </li>
          <li>
            Seleccion: {context.auto_selected ? "automatica" : "explicita"}
            {context.report_id ? " · reporte" : ""}
          </li>
          <li>
            Tokens: {reply.usage.prompt_tokens ?? "—"} entrada /{" "}
            {reply.usage.completion_tokens ?? "—"} salida
          </li>
        </ul>
      </details>
      {reply.warnings.length > 0 ? (
        <ul className="reply-meta__warnings">
          {reply.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
