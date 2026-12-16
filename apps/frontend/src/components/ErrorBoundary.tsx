import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  error: Error | null;
  copied: boolean;
}

/**
 * Evita que un error de render deje la interfaz en blanco.
 * Muestra un mensaje claro y un diagnostico copiable para reportar el fallo.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null, copied: false };

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Error no controlado en la interfaz", error, info.componentStack);
  }

  private diagnostics(): string {
    const error = this.state.error;
    const location =
      typeof window !== "undefined" ? `${window.location.href}` : "sin ubicacion";
    const agent =
      typeof navigator !== "undefined" ? navigator.userAgent : "sin navegador";
    return [
      "ARQ-AI - diagnostico de interfaz",
      `fecha: ${new Date().toISOString()}`,
      `ubicacion: ${location}`,
      `navegador: ${agent}`,
      `error: ${error?.name ?? "Error"}: ${error?.message ?? "desconocido"}`,
      "",
      error?.stack ?? "sin pila de llamadas",
    ].join("\n");
  }

  private copyDiagnostics = async (): Promise<void> => {
    try {
      await navigator.clipboard.writeText(this.diagnostics());
      this.setState({ copied: true });
    } catch {
      this.setState({ copied: false });
    }
  };

  render(): ReactNode {
    const { error, copied } = this.state;
    if (!error) {
      return this.props.children;
    }
    return (
      <div className="app-shell">
        <main className="main error-fallback" role="alert">
          <section className="card">
            <h2>Algo salio mal en la interfaz</h2>
            <p className="muted">
              Sus proyectos y archivos no se modificaron. Recargue la pagina para continuar;
              si el problema persiste, copie el diagnostico y reportelo.
            </p>
            <p className="error-fallback__message">
              <strong>Detalle:</strong> {error.message || "Error desconocido"}
            </p>
            <div className="error-fallback__actions">
              <button
                type="button"
                className="button button--primary"
                onClick={() => window.location.reload()}
              >
                Recargar pagina
              </button>
              <button
                type="button"
                className="button button--ghost"
                onClick={() => void this.copyDiagnostics()}
              >
                {copied ? "Diagnostico copiado" : "Copiar diagnostico"}
              </button>
            </div>
            <details className="error-fallback__details">
              <summary>Detalle tecnico</summary>
              <pre>{this.diagnostics()}</pre>
            </details>
          </section>
        </main>
      </div>
    );
  }
}
