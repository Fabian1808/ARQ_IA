# Seguridad de ARQ-AI

ARQ-AI es un prototipo local-first para uso personal o academico. No certifica normativa ni debe exponerse a Internet. Esta politica resume el alcance de seguridad y como reportar un problema.

## Versiones cubiertas

Solo la rama `main` recibe correcciones de seguridad. El proyecto esta en version `0.0.0` y no mantiene versiones anteriores.

## Como reportar una vulnerabilidad

- Use el reporte privado de vulnerabilidades de GitHub (**Security -> Advisories -> Report a vulnerability**) en el repositorio `Fabian1808/ARQ_IA`, o un canal privado acordado con el propietario.
- No abra un issue publico con una vulnerabilidad explotable, secretos, rutas locales personales ni planos reales.
- Incluya: commit o version, sistema operativo, pasos para reproducir, impacto esperado, y registros o capturas saneados.
- Si su reporte involucra un archivo real, reemplacelo por un DXF sintetico minimo o por los fixtures FX-01..FX-10.

La respuesta es de mejor esfuerzo, sin SLA ni programa de recompensas.

## Alcance y controles actuales

- **Acceso local por defecto:** el backend solo acepta clientes loopback (`127.0.0.1`/`::1`) salvo `ALLOW_REMOTE=true`; `API_TOKEN` es opcional y se compara en tiempo constante (`ADR-0006`).
- **Sin secretos en Git:** `.env`, `data/`, `backups/`, reportes y planos reales estan ignorados; use `.env.example` como plantilla.
- **Originales intactos:** las cargas se validan por extension, tamano y contenido DXF; los analisis trabajan sobre `working/` y nunca modifican `originals/`.
- **Trazabilidad:** cada respuesta de error lleva `request_id`; las operaciones relevantes se auditan en `audit_events`.
- **IA local:** el asistente recibe solo resumenes verificados (`tasks.result`/`reports.metadata`), nunca el DXF ni rutas absolutas (`ADR-0004`).
- **Dependencias:** el proyecto prioriza pocas dependencias; revise avisos de `pip`/`npm` antes de actualizar.

## Fuera de alcance

- Despliegue multiusuario, autenticacion/autorizacion completa, WAF, aislamiento de red y cumplimiento normativo formal.
- Planos reales de terceros o datos personales sensibles.
- Ingenieria social, denegacion de servicio en equipos locales y ataques que requieran acceso fisico o control previo de la maquina.

## Divulgacion responsable

Evite publicar detalles explotables hasta que exista una correccion o mitigacion coordinada. Si el reporte afecta a un tercero (por ejemplo, una dependencia), reportelo tambien a ese proyecto.
