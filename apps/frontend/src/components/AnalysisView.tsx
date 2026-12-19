import { reportDownloadUrl } from "../api";
import {
  formatArea,
  formatDate,
  formatLength,
  formatNumber,
  plural,
  severityLabel,
  shortHash,
  statusLabel,
  unitSymbol,
} from "../format";
import type { Analysis } from "../types";
import { warningHelpFor } from "../warningHelp";
import { GeometryViewer } from "./GeometryViewer";

interface AnalysisViewProps {
  analysis: Analysis;
  onOpenReports: () => void;
}

export function AnalysisView({ analysis, onOpenReports }: AnalysisViewProps) {
  const source = analysis.source;
  const units = unitSymbol(source?.units);
  const summary = analysis.summary;
  const isFailed = analysis.status === "failed" || analysis.status === "cancelled";
  const failureMessage =
    typeof analysis.error?.message === "string" ? analysis.error.message : null;
  const statusTone = isFailed
    ? "danger"
    : analysis.status === "completed_with_warnings"
      ? "warning"
      : "ok";

  const warningCodeList = [...new Set(analysis.warnings.map((warning) => warning.code))];

  const cards = [
    { label: "Polilineas", value: summary.detected },
    { label: "Validas", value: summary.valid, tone: "ok" },
    { label: "Abiertas", value: summary.open, tone: summary.open ? "warning" : undefined },
    { label: "Invalidas", value: summary.invalid, tone: summary.invalid ? "danger" : undefined },
    {
      label: "Advertencias",
      value: summary.warnings,
      tone: summary.warnings ? "warning" : undefined,
    },
    { label: "Entidades", value: summary.entities_total },
    { label: "Capas", value: summary.layers },
    { label: "Textos", value: summary.texts },
  ];

  return (
    <section className="analysis" aria-label="Resultado del analisis">
      <div className="panel-heading">
        <div>
          <h3>Resultado del analisis</h3>
          <p className="muted">
            Estado: <strong>{statusLabel(analysis.status)}</strong> ·{" "}
            {formatDate(analysis.completed_at ?? analysis.created_at)}
          </p>
        </div>
        <span className={`pill pill--${statusTone}`}>
          {analysis.execution_mode === "read_only" ? "Solo lectura" : analysis.execution_mode}
        </span>
      </div>

      {isFailed ? (
        <p className="inline-warning">
          {failureMessage ??
            "El analisis no genero resultados. Revise el historial o vuelva a intentarlo."}
        </p>
      ) : null}

      <div className="source-strip">
        <div>
          <span className="source-strip__label">Archivo</span>
          <strong>{source?.filename ?? "—"}</strong>
        </div>
        <div>
          <span className="source-strip__label">Unidades DXF</span>
          <strong>{source ? `${source.units_label} (${source.units})` : "desconocidas"}</strong>
        </div>
        <div>
          <span className="source-strip__label">Version DXF</span>
          <strong>{source?.dxf_version ?? "—"}</strong>
        </div>
        <div>
          <span className="source-strip__label">SHA-256</span>
          <code title={source?.file_hash}>{shortHash(source?.file_hash)}</code>
        </div>
        <div>
          <span className="source-strip__label">Tolerancia</span>
          <strong>{source ? formatNumber(source.tolerance, 6) : "—"}</strong>
        </div>
      </div>

      {source && !source.units_known ? (
        <p className="inline-warning">
          Las unidades del dibujo no estan definidas en <code>$INSUNITS</code>. Las areas se
          muestran en unidades del dibujo y no se convierten a m².
        </p>
      ) : null}

      <div className="stat-grid">
        {cards.map((card) => (
          <div className={`stat${card.tone ? ` stat--${card.tone}` : ""}`} key={card.label}>
            <span className="stat__value">{card.value}</span>
            <span className="stat__label">{card.label}</span>
          </div>
        ))}
      </div>

      {!isFailed ? <GeometryViewer key={analysis.task_id} taskId={analysis.task_id} /> : null}

      <div className="table-wrap">
        <table className="data-table">
          <caption className="sr-only">Areas y perimetros por polilinea</caption>
          <thead>
            <tr>
              <th scope="col">Handle</th>
              <th scope="col">Capa</th>
              <th scope="col">Estado</th>
              <th scope="col">Cerrada</th>
              <th scope="col">Area</th>
              <th scope="col">Area (m²)</th>
              <th scope="col">Perimetro</th>
              <th scope="col">Perimetro (m)</th>
              <th scope="col">Arcos</th>
            </tr>
          </thead>
          <tbody>
            {analysis.results.length === 0 ? (
              <tr>
                <td colSpan={9} className="muted">
                  {isFailed ? "El analisis no genero resultados." : "No se detectaron polilineas."}
                </td>
              </tr>
            ) : (
              analysis.results.map((result) => (
                <tr key={result.handle}>
                  <td>
                    <code>{result.handle}</code>
                  </td>
                  <td>{result.layer}</td>
                  <td>
                    <span className={`pill pill--${result.valid ? "ok" : "warning"}`}>
                      {statusLabel(result.status)}
                    </span>
                  </td>
                  <td>{result.closed ? "Si" : "No"}</td>
                  <td>{formatArea(result.area, units)}</td>
                  <td>{result.area_m2 === null ? "—" : formatArea(result.area_m2, "m")}</td>
                  <td>{formatLength(result.perimeter, units)}</td>
                  <td>
                    {result.perimeter_m === null ? "—" : formatLength(result.perimeter_m, "m")}
                  </td>
                  <td>{result.has_bulges ? "Si" : "No"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {analysis.warnings.length > 0 ? (
        <div className="subsection">
          <h4>Advertencias ({analysis.warnings.length})</h4>
          <ul className="warning-list">
            {analysis.warnings.map((warning, index) => (
              <li key={`${warning.code}-${warning.entity_handle ?? index}`}>
                <span
                  className={`pill pill--${warning.severity === "error" ? "danger" : "warning"}`}
                >
                  {severityLabel(warning.severity)}
                </span>{" "}
                <code>{warning.code}</code> — {warning.message}
                {warning.entity_handle ? (
                  <span className="muted"> (handle {warning.entity_handle})</span>
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p className="muted">Sin advertencias para este analisis.</p>
      )}

      <details className="subsection">
        <summary>Como leer este resultado</summary>
        <ul className="plain-list analysis-help">
          <li>
            El <strong>area</strong> es geometrica de contornos cerrados validos; no es area util ni
            considera huecos, espesores o normativa.
          </li>
          <li>
            Las <strong>unidades</strong> salen de <code>$INSUNITS</code>; si no estan declaradas,
            las medidas quedan en unidades del dibujo y no se convierten a metros.
          </li>
          <li>
            La <strong>tolerancia</strong> numerica y el metodo acompanan cada resultado y el
            reporte descargable.
          </li>
          <li>
            Los resultados son <strong>observaciones</strong> para revision profesional, no
            certificaciones.
          </li>
        </ul>
        {warningCodeList.length > 0 ? (
          <>
            <h4>Glosario de advertencias de este analisis</h4>
            <ul className="plain-list">
              {warningCodeList.map((code) => {
                const help = warningHelpFor(code);
                return (
                  <li key={code}>
                    <code>{code}</code>:{" "}
                    {help ? (
                      <>
                        <strong>{help.title}</strong> — {help.explanation}
                      </>
                    ) : (
                      "Sin glosario especifico; revise el mensaje y el handle."
                    )}
                  </li>
                );
              })}
            </ul>
          </>
        ) : null}
      </details>

      <details className="subsection" open>
        <summary>Inventario del dibujo</summary>
        <div className="inventory-grid">
          <div>
            <h4>Entidades por tipo</h4>
            {Object.keys(analysis.inventory.entity_counts).length === 0 ? (
              <p className="muted">Sin datos.</p>
            ) : (
              <ul className="plain-list">
                {Object.entries(analysis.inventory.entity_counts).map(([type, count]) => (
                  <li key={type}>
                    <code>{type}</code>: {count}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div>
            <h4>Capas</h4>
            {analysis.inventory.layers.length === 0 ? (
              <p className="muted">Sin capas.</p>
            ) : (
              <ul className="plain-list">
                {analysis.inventory.layers.map((layer) => (
                  <li key={layer.name}>
                    <strong>{layer.name}</strong> · {layer.entity_count}{" "}
                    {plural(layer.entity_count, "entidad", "entidades")} ·{" "}
                    <span className="muted">{layer.linetype ?? "sin definicion"}</span>{" "}
                    {layer.defined_in_table ? null : (
                      <span
                        className="pill pill--warning"
                        title="La entidad usa una capa que no existe en la tabla LAYER del DXF."
                      >
                        capa implicita
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div>
            <h4>Bloques y cotas</h4>
            <ul className="plain-list">
              <li>
                Definiciones: <strong>{analysis.inventory.blocks.definitions.length}</strong>
              </li>
              <li>
                Inserciones: <strong>{analysis.inventory.blocks.total_insert_entities}</strong>
              </li>
              <li>
                En modelo: <strong>{analysis.inventory.blocks.modelspace_inserts}</strong>
              </li>
              <li>
                Cotas: <strong>{analysis.inventory.dimensions.length}</strong>
              </li>
            </ul>
          </div>
          <div>
            <h4>Textos</h4>
            {analysis.inventory.texts.length === 0 ? (
              <p className="muted">Sin textos.</p>
            ) : (
              <ul className="plain-list">
                {analysis.inventory.texts.slice(0, 12).map((text) => (
                  <li key={text.handle}>
                    “{text.text}”{" "}
                    {text.out_of_bounds ? (
                      <span className="pill pill--warning">fuera de limites</span>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </details>

      <div className="analysis__footer">
        <p className="muted">
          El area es geometrica (contorno cerrado). No equivale al area util, no considera huecos,
          espesores ni normativa.
        </p>
        {analysis.report_id ? (
          <div className="download-row">
            <span>Reporte:</span>
            {analysis.report_formats.map((format) => (
              <a
                className="button button--ghost button--small"
                key={format}
                href={reportDownloadUrl(analysis.report_id as string, format)}
                download
              >
                Descargar {format.toUpperCase()}
              </a>
            ))}
            <button type="button" className="button button--link" onClick={onOpenReports}>
              Ver todos los reportes
            </button>
          </div>
        ) : null}
      </div>
    </section>
  );
}
