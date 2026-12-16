# ARQ-AI --- Master Plan del Ecosistema Inteligente de Arquitectura

**Documento:** ARQ-AI_MASTER_PLAN.md\
**Versión:** 1.0\
**Estado:** Plan maestro de implementación\
**Enfoque:** Proyecto académico y técnico, modular, local-first e
híbrido\
**Ámbito:** AutoCAD, Revit, SketchUp, planos arquitectónicos 2D,
modelado 3D e instalaciones eléctricas y sanitarias\
**País de referencia normativa:** Perú\
**Audiencia:** Estudiante de Arquitectura, desarrolladores y
colaboradores técnicos

------------------------------------------------------------------------

## 0. Propósito y reglas fundamentales

ARQ-AI será un asistente de arquitectura que conecte herramientas de
inteligencia artificial con flujos de trabajo CAD, BIM y modelado 3D. Su
función es apoyar la interpretación de documentos, extracción de
información, automatización de tareas repetitivas, cálculo geométrico,
generación de reportes y aprendizaje técnico.

No será un sistema que sustituya el criterio de arquitectos, ingenieros,
docentes ni profesionales responsables. No aprobará expedientes, no
certificará cumplimiento normativo y no dimensionará instalaciones o
elementos estructurales sin datos, métodos de cálculo y revisión
profesional apropiados.

### 0.1 Objetivos principales

1.  Centralizar proyectos, archivos, conversaciones, tareas y
    resultados.
2.  Permitir consultas sobre planos y documentos con trazabilidad.
3.  Extraer información verificable desde DXF y, en etapas posteriores,
    desde DWG/RVT/SKP.
4.  Automatizar operaciones CAD mediante rutinas revisadas.
5.  Consultar y extraer información BIM mediante integraciones
    oficiales.
6.  Apoyar la coordinación de planos arquitectónicos, eléctricos y
    sanitarios.
7.  Calcular áreas, perímetros y cantidades con código determinista.
8.  Consultar una biblioteca documental versionada.
9.  Generar reportes en Excel, CSV, PDF y DOCX.
10. Explicar conceptos y procedimientos para apoyar el aprendizaje de la
    estudiante.

### 0.2 Principios no negociables

-   **La geometría se calcula con código, no se adivina con un LLM.**
-   **La IA no inventa cotas, escalas, niveles, materiales ni
    especificaciones.**
-   Los archivos originales nunca se sobrescriben automáticamente.
-   Toda modificación se ejecuta sobre una copia de trabajo.
-   Toda acción de escritura requiere una previsualización y
    autorización.
-   Los resultados deben indicar archivo de origen, versión, unidades y
    método.
-   La normativa debe tener fuente, edición, fecha y ámbito de
    aplicación.
-   Los hallazgos se clasifican como observaciones, no como
    certificaciones.
-   La información confidencial no se envía a servicios externos sin
    autorización.
-   Las integraciones deben utilizar APIs y mecanismos permitidos por
    sus licencias.

------------------------------------------------------------------------

# PARTE I --- ALCANCE Y PRODUCTO

## 1. Usuarios y escenarios de uso

### 1.1 Usuario principal

Estudiante universitaria de Arquitectura que utiliza:

-   AutoCAD para planos 2D.
-   Revit para modelado y documentación BIM.
-   SketchUp para modelado conceptual y visualización.
-   Documentos PDF, Word y hojas de cálculo.
-   Planos arquitectónicos, eléctricos y sanitarios.

### 1.2 Casos de uso prioritarios

  -----------------------------------------------------------------------
  ID                      Caso de uso             Prioridad
  ----------------------- ----------------------- -----------------------
  UC-001                  Crear un proyecto y     P0
                          organizar sus archivos  

  UC-002                  Consultar al asistente  P0
                          sobre un proyecto       

  UC-003                  Cargar y analizar un    P0
                          DXF                     

  UC-004                  Extraer capas, textos,  P0
                          bloques y entidades     

  UC-005                  Calcular áreas y        P0
                          perímetros de           
                          geometrías válidas      

  UC-006                  Detectar polilíneas     P0
                          abiertas y geometrías   
                          sospechosas             

  UC-007                  Exportar cuadros de     P0
                          áreas a Excel/CSV       

  UC-008                  Generar una rutina      P1
                          AutoLISP revisable      

  UC-009                  Ejecutar una rutina     P1
                          aprobada sobre copia de 
                          trabajo                 

  UC-010                  Extraer información     P2
                          desde Revit             

  UC-011                  Crear herramientas de   P2
                          SketchUp                

  UC-012                  Comparar información de P2
                          arquitectura y MEP      

  UC-013                  Consultar normativa y   P2
                          documentos con citas    

  UC-014                  Generar memorias y      P2
                          reportes a partir de    
                          datos aprobados         
  -----------------------------------------------------------------------

P0 representa el producto mínimo funcional. No se debe comenzar con
UC-010 a UC-014 antes de estabilizar los casos P0.

## 2. Alcance por módulos

### 2.1 ARQ Assistant

-   Interfaz conversacional.
-   Contexto por proyecto.
-   Historial de tareas.
-   Selección de herramientas autorizadas.
-   Explicación paso a paso.
-   Respuestas con referencias a archivos y documentos.

### 2.2 ARQ CAD

-   Inspección de DXF.
-   Inventario de capas y entidades.
-   Extracción de textos, bloques y cotas.
-   Análisis de polilíneas.
-   Cálculo de áreas y perímetros.
-   Exportación de resultados.
-   Generación de scripts AutoLISP.
-   Ejecución controlada mediante AutoCAD.

### 2.3 ARQ BIM

-   Complemento para Revit.
-   Extracción de habitaciones, áreas, niveles y parámetros.
-   Inventario de puertas, ventanas y categorías permitidas.
-   Reportes de parámetros faltantes.
-   Exportación tabular.
-   Comparación de versiones de datos.

### 2.4 ARQ 3D

-   Extensión Ruby para SketchUp.
-   Creación de geometría y componentes repetitivos.
-   Organización de grupos y etiquetas.
-   Extracción de dimensiones.
-   Preparación de información para visualización.

### 2.5 ARQ MEP

-   Lectura asistida de planos eléctricos y sanitarios.
-   Catálogo configurable de símbolos.
-   Registro de elementos detectados.
-   Comparación de referencias y leyendas.
-   Identificación de posibles inconsistencias.
-   Reporte con evidencia para revisión humana.

No se deben calcular ni aprobar circuitos, secciones de conductores,
protecciones, diámetros, pendientes o capacidades de sistemas sin un
módulo de ingeniería validado, datos completos y revisión de un
profesional competente.

### 2.6 ARQ Metrics

-   Cálculo geométrico.
-   Cuadros de áreas.
-   Conteos por categoría.
-   Metrados preliminares.
-   Exportación Excel/CSV.
-   Reglas de redondeo documentadas.
-   Comparación entre resultados y datos de referencia.

### 2.7 ARQ Knowledge

-   Biblioteca de documentos.
-   Extracción de texto y tablas.
-   Segmentación por secciones.
-   Búsqueda semántica.
-   Citas a documento, versión y página.
-   Alertas por documentos obsoletos.
-   Separación entre normativa oficial, material académico y
    documentación de fabricante.

------------------------------------------------------------------------

# PARTE II --- ARQUITECTURA TÉCNICA

## 3. Arquitectura lógica

La solución seguirá un enfoque modular con un backend central y
adaptadores especializados.

``` text
┌──────────────────────────────────────────────────────┐
│                 FRONTEND WEB LOCAL                    │
│  Proyectos | Chat | Archivos | Resultados | Ajustes   │
└──────────────────────────┬───────────────────────────┘
                           │ HTTPS / REST
┌──────────────────────────▼───────────────────────────┐
│                    API GATEWAY                         │
│              FastAPI + autenticación                   │
└──────────────────────────┬───────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────┐
│                 APPLICATION CORE                      │
│ Proyectos | Tareas | Permisos | Auditoría | Eventos  │
└──────────────┬───────────────────────┬────────────────┘
               │                       │
┌──────────────▼─────────────┐  ┌──────▼────────────────┐
│      AI ORCHESTRATOR       │  │   DOMAIN SERVICES     │
│ Planificación y agentes   │  │ Geometría, documentos │
│ LLM + tool registry        │  │ reportes y validación │
└──────────────┬─────────────┘  └──────┬────────────────┘
               │                       │
┌──────────────▼───────────────────────▼────────────────┐
│                    ADAPTERS                             │
│ AutoCAD/DXF | Revit API | SketchUp Ruby | PDF/Office  │
└──────────────────────────┬────────────────────────────┘
                           │
┌──────────────────────────▼────────────────────────────┐
│ DATA LAYER                                              │
│ PostgreSQL | pgvector | File storage | Audit logs      │
└───────────────────────────────────────────────────────┘
```

### 3.1 Decisiones arquitectónicas

-   Monolito modular al inicio; microservicios solo si una necesidad
    real lo justifica.
-   API REST para frontend y conectores.
-   Procesamiento pesado fuera del ciclo de petición HTTP.
-   Tareas largas mediante una cola de trabajos cuando sea necesario.
-   Adaptadores independientes por software.
-   Persistencia relacional para entidades del negocio.
-   Archivos binarios fuera de PostgreSQL; la base almacena metadatos y
    rutas.
-   Modelos de IA intercambiables mediante una interfaz común.
-   Operaciones CAD/BIM aisladas de la lógica conversacional.

## 4. Stack tecnológico

  -----------------------------------------------------------------------
  Capa                    Tecnología inicial      Justificación
  ----------------------- ----------------------- -----------------------
  Lenguaje backend        Python 3.12 o versión   Ecosistema de datos y
                          compatible validada     automatización

  API                     FastAPI                 API tipada y
                                                  documentación
                                                  automática

  Validación              Pydantic                Contratos de
                                                  entrada/salida

  Frontend                React + TypeScript      Interfaz mantenible

  UI                      Vite + biblioteca de    Desarrollo web local
                          componentes             

  Base de datos           PostgreSQL              Persistencia
                                                  estructurada

  Búsqueda vectorial      pgvector                RAG en una sola base

  IA local                Ollama                  Ejecución local de
                                                  modelos

  IA remota               Adaptador opcional de   Tareas que superen
                          proveedor               capacidad local

  DXF                     ezdxf                   Lectura y escritura DXF

  AutoCAD                 AutoLISP y .NET API     Automatización dentro
                                                  del CAD

  Revit                   Revit API con C#        Complemento BIM

  SketchUp                Ruby API                Extensiones y
                                                  herramientas

  Datos                   pandas, NumPy           Tablas y cálculos

  PDF                     PyMuPDF                 Extracción de texto y
                                                  páginas

  Excel                   openpyxl / pandas       Reportes

  Word                    python-docx             Documentos

  Pruebas                 pytest                  Pruebas backend

  Calidad                 Ruff, mypy              Formato y análisis
                                                  estático

  Versionamiento          Git                     Historial de código

  Contenedores            Docker Compose          Servicios de
                                                  infraestructura
  -----------------------------------------------------------------------

### 4.1 Compatibilidad de versiones

No fijar versiones por intuición. Antes de iniciar cada integración:

1.  Registrar la versión de Windows.
2.  Registrar versiones instaladas de AutoCAD, Revit y SketchUp.
3.  Consultar la matriz oficial de compatibilidad.
4.  Crear un entorno de prueba.
5.  Congelar versiones probadas en archivos de dependencias.
6.  Documentar cambios y migraciones.

Las APIs de Autodesk y SketchUp pueden variar según la versión del
producto. La compatibilidad debe validarse en el entorno real.

## 5. Topología de despliegue

### 5.1 Modo local

-   Frontend servido localmente.
-   FastAPI en localhost.
-   PostgreSQL local o en contenedor.
-   Ollama en el equipo.
-   Archivos de proyectos en una carpeta de datos dedicada.
-   Conectores CAD/BIM ejecutándose en la misma estación de trabajo.

### 5.2 Modo híbrido

El backend puede utilizar un proveedor externo para tareas concretas.
Antes de enviar contenido:

-   Mostrar qué datos se transmitirán.
-   Solicitar consentimiento.
-   Permitir desactivar servicios externos.
-   No enviar archivos completos si basta con metadatos o fragmentos.
-   Registrar proveedor, modelo y finalidad.
-   Evitar enviar información sensible de proyectos académicos o de
    terceros.

------------------------------------------------------------------------

# PARTE III --- DISEÑO DE AGENTES Y HERRAMIENTAS

## 6. Orquestador

El orquestador interpreta la solicitud, identifica el proyecto, valida
permisos y decide qué herramienta puede ejecutarla.

### 6.1 Flujo obligatorio

1.  Recibir solicitud.
2.  Identificar usuario y proyecto.
3.  Clasificar intención.
4.  Validar archivos disponibles.
5.  Seleccionar agente.
6.  Validar esquema de entrada.
7.  Comprobar permisos.
8.  Ejecutar en modo lectura o preparar propuesta.
9.  Validar salida.
10. Guardar resultado y auditoría.
11. Presentar evidencia y advertencias.

### 6.2 Restricciones

-   El LLM no construye consultas SQL arbitrarias para producción.
-   El LLM no ejecuta comandos de sistema.
-   El LLM no recibe acceso irrestricto al disco.
-   Las herramientas tienen parámetros tipados y listas permitidas.
-   Se limita el tiempo, memoria y tamaño de archivos.
-   Las acciones de escritura requieren autorización explícita.
-   Se bloquean rutas fuera del directorio autorizado del proyecto.

## 7. Agentes

  -----------------------------------------------------------------------
  Agente                  Responsabilidad         Herramientas permitidas
  ----------------------- ----------------------- -----------------------
  CAD Agent               Inspección de dibujos   DXF parser, CAD
                                                  connector

  BIM Agent               Datos de Revit          Revit add-in,
                                                  exportador

  SketchUp Agent          Modelos 3D              SketchUp extension

  MEP Agent               Revisión de             Symbol catalog,
                          instalaciones           geometry checks

  Metrics Agent           Cálculos y cuadros      Geometry engine, pandas

  Knowledge Agent         Consulta documental     Document search, RAG

  Report Agent            Entregables             Excel, PDF, DOCX

  Validator Agent         Calidad y consistencia  Validadores
                                                  deterministas
  -----------------------------------------------------------------------

### 7.1 Contrato de agente

Cada agente debe declarar:

-   Identificador y versión.
-   Descripción.
-   Acciones permitidas.
-   Esquemas de entrada y salida.
-   Dependencias.
-   Permisos requeridos.
-   Límites de ejecución.
-   Pruebas asociadas.
-   Nivel de riesgo.

No crear un agente sin al menos una herramienta real y una prueba
automatizada.

## 8. Contratos de tareas

Ejemplo conceptual de tarea:

``` json
{
  "task_id": "uuid",
  "project_id": "uuid",
  "agent_id": "cad_agent",
  "action": "extract_rooms",
  "input": {
    "file_id": "uuid",
    "units": "m"
  },
  "options": {
    "calculate_area": true,
    "calculate_perimeter": true,
    "detect_open_boundaries": true
  },
  "execution": {
    "mode": "read_only",
    "timeout_seconds": 120
  }
}
```

Respuesta:

``` json
{
  "task_id": "uuid",
  "status": "completed_with_warnings",
  "summary": {
    "detected": 8,
    "valid": 6,
    "warnings": 2
  },
  "results": [],
  "warnings": [],
  "source": {
    "file_id": "uuid",
    "file_hash": "sha256",
    "units": "m"
  }
}
```

Los ejemplos son contratos de diseño. Los campos definitivos se
implementarán con Pydantic y JSON Schema.

------------------------------------------------------------------------

# PARTE IV --- INTEGRACIONES CAD, BIM Y 3D

## 9. AutoCAD y DXF

### 9.1 Estrategia

Implementar por niveles:

**Nivel A --- DXF sin AutoCAD abierto**

-   Utilizar ezdxf.
-   Inspeccionar capas y entidades.
-   Extraer textos, bloques, cotas y polilíneas.
-   Calcular geometría.
-   Exportar reportes.

**Nivel B --- AutoLISP**

-   Crear comandos de productividad.
-   Mantener rutinas pequeñas y documentadas.
-   Validar selección de entidades.
-   Evitar cambios destructivos.
-   Probar con copias de archivos.

**Nivel C --- .NET API**

-   Complemento con interfaz dentro de AutoCAD.
-   Comunicación local autenticada con backend.
-   Operaciones de lectura y escritura controladas.
-   Manejo de errores y compatibilidad por versión.

### 9.2 Comandos iniciales

  Comando      Resultado
  ------------ --------------------------------------
  ARQ-INFO     Resumen del dibujo
  ARQ-LAYERS   Inventario y revisión de capas
  ARQ-AREAS    Cuadro de áreas
  ARQ-ROOMS    Identificación y etiquetado asistido
  ARQ-OPEN     Contornos abiertos
  ARQ-DUP      Posibles entidades duplicadas
  ARQ-EXPORT   Exportación de datos
  ARQ-REPORT   Reporte de observaciones

### 9.3 Reglas geométricas

-   Identificar unidades del dibujo; no asumir metros.
-   Distinguir área geométrica de área útil arquitectónica.
-   Revisar polilíneas cerradas.
-   Tratar arcos y bulges correctamente.
-   Detectar autointersecciones.
-   Registrar tolerancia numérica.
-   No unir automáticamente contornos ambiguos.
-   No considerar todo contorno cerrado como habitación.
-   Asociar nombres solo cuando exista evidencia suficiente.

### 9.4 Pruebas CAD

Crear archivos de referencia que incluyan:

-   Polilínea rectangular cerrada.
-   Polilínea abierta.
-   Polilínea con arco.
-   Contorno autointersectado.
-   Bloques anidados.
-   Dibujo en milímetros.
-   Dibujo en metros.
-   Entidades duplicadas.
-   Textos fuera de los límites.
-   Contornos superpuestos.

Cada prueba tendrá un resultado esperado revisado manualmente.

## 10. Revit y BIM

### 10.1 Estrategia

Crear un complemento C# mediante Revit API.

Primera versión:

-   Comando para extraer habitaciones.
-   Exportación de áreas, perímetros, nombres y niveles.
-   Inventario de puertas y ventanas.
-   Lectura de parámetros seleccionados.
-   Reporte de parámetros vacíos.
-   Exportación CSV/JSON.

### 10.2 Restricciones técnicas

-   Respetar el modelo de ejecución de Revit API.
-   Ejecutar acceso al documento mediante mecanismos autorizados por la
    API, como ExternalCommand y ExternalEvent cuando corresponda.
-   No asumir que operaciones de Revit pueden ejecutarse libremente
    desde hilos secundarios.
-   No modificar elementos sin transacción válida.
-   Registrar elementos afectados.
-   Probar con copias del modelo.

### 10.3 Evolución

Después de la extracción de datos:

-   Comparación entre vistas y categorías.
-   Reglas de consistencia.
-   Parámetros compartidos.
-   Reportes de coordinación.
-   Automatización de documentación.
-   Integración con modelos MEP.

## 11. SketchUp

### 11.1 Estrategia

Crear una extensión Ruby con:

-   Menú ARQ-AI.
-   Panel de herramientas.
-   Lectura de selección.
-   Extracción de grupos y componentes.
-   Lectura de dimensiones.
-   Creación de componentes repetitivos.
-   Exportación de metadatos.

### 11.2 Seguridad y calidad

-   No ejecutar Ruby generado por un LLM sin revisión.
-   Las operaciones deben usar herramientas previamente implementadas.
-   Mantener compatibilidad con la versión instalada.
-   Utilizar copias del modelo para pruebas.
-   Documentar unidades y transformaciones.

------------------------------------------------------------------------

# PARTE V --- INSTALACIONES ELÉCTRICAS Y SANITARIAS

## 12. ARQ MEP

El módulo MEP comienza como herramienta de organización y revisión
asistida, no como motor de diseño o certificación.

### 12.1 Datos de entrada

-   Plano arquitectónico.
-   Plano eléctrico.
-   Plano sanitario.
-   Leyenda de símbolos.
-   Escala y unidades.
-   Niveles y referencias disponibles.
-   Especificaciones del proyecto.
-   Normativa aplicable y su edición.

### 12.2 Catálogo de símbolos

Mantener un catálogo editable con:

-   Código del símbolo.
-   Disciplina.
-   Nombre.
-   Representación.
-   Descripción.
-   Fuente.
-   Versión.
-   Confianza de identificación.

La detección automática debe permitir confirmar o corregir cada símbolo.

### 12.3 Reglas iniciales

-   Símbolos sin etiqueta.
-   Etiquetas sin símbolo asociado.
-   Elementos fuera de la leyenda.
-   Referencias de plano faltantes.
-   Diferencias entre cuadros y elementos representados.
-   Posibles cruces geométricos.
-   Elementos cuya conexión no puede determinarse.
-   Diferencias de ubicación entre disciplinas.

### 12.4 Coordinación espacial

Una intersección en una vista 2D no demuestra por sí sola una
interferencia física. Para emitir una observación espacial se requiere
información suficiente de escala, nivel, altura, profundidad y sistema
de coordenadas.

### 12.5 Revisión profesional

Los resultados deben clasificarse:

-   Hallazgo automático confirmado por regla.
-   Posible inconsistencia.
-   Requiere información adicional.
-   Requiere revisión de especialista.
-   No evaluable con los archivos disponibles.

------------------------------------------------------------------------

# PARTE VI --- DOCUMENTOS, CONOCIMIENTO Y RAG

## 13. Biblioteca técnica

### 13.1 Fuentes

Priorizar:

1.  Documentación oficial del Estado peruano.
2.  Reglamento Nacional de Edificaciones vigente y sus modificaciones.
3.  Normas técnicas aplicables obtenidas legalmente.
4.  Manuales oficiales de Autodesk y SketchUp.
5.  Documentación de fabricantes.
6.  Material académico con permiso de uso.

No asumir que un PDF descargado es la versión vigente. Cada documento
requiere verificación de fuente y fecha.

### 13.2 Metadatos documentales

Cada documento debe guardar:

-   Título.
-   Entidad emisora.
-   Tipo documental.
-   Código o número.
-   Edición.
-   Fecha de publicación.
-   Fecha de consulta.
-   URL o procedencia.
-   Estado de vigencia verificado.
-   Disciplina.
-   Páginas.
-   Hash del archivo.

### 13.3 Pipeline RAG

1.  Cargar documento.
2.  Validar tipo y tamaño.
3.  Extraer texto y tablas.
4.  Identificar páginas y secciones.
5.  Limpiar sin eliminar referencias.
6.  Dividir en fragmentos con contexto.
7.  Generar embeddings.
8.  Guardar texto, metadatos y vectores.
9.  Recuperar fragmentos relevantes.
10. Responder con citas y advertencias.

### 13.4 Reglas de respuesta

-   Si no encuentra respaldo, debe decirlo.
-   No debe inventar artículos ni numerales.
-   Debe distinguir norma obligatoria de recomendación.
-   Debe mostrar documento y página/sección.
-   Debe informar si la vigencia no está verificada.
-   Debe pedir datos adicionales cuando la consulta sea ambigua.

------------------------------------------------------------------------

# PARTE VII --- DATOS Y PERSISTENCIA

## 14. Modelo de datos inicial

Entidades principales:

  Tabla             Propósito
  ----------------- ----------------------------
  users             Usuarios
  projects          Proyectos arquitectónicos
  project_members   Acceso a proyectos
  files             Archivos y metadatos
  file_versions     Versiones y hashes
  tasks             Tareas solicitadas
  task_runs         Ejecuciones
  agent_registry    Agentes registrados
  tool_registry     Herramientas autorizadas
  observations      Hallazgos
  reports           Reportes generados
  documents         Documentos de conocimiento
  document_chunks   Fragmentos documentales
  audit_events      Registro de acciones

### 14.1 Reglas de persistencia

-   Identificadores UUID.
-   Fechas almacenadas en UTC.
-   Hash SHA-256 de cada archivo.
-   No almacenar archivos binarios grandes directamente en tablas.
-   Relacionar cada resultado con la versión exacta del archivo.
-   Mantener estados de tarea normalizados.
-   Aplicar migraciones versionadas.
-   Respaldar base de datos y archivos.

## 15. Organización de archivos

Estructura de datos por proyecto:

``` text
data/
└── projects/
    └── <project_id>/
        ├── originals/
        ├── working/
        ├── exports/
        ├── reports/
        ├── previews/
        ├── references/
        └── manifests/
```

Reglas:

-   `originals/` es de solo lectura para la aplicación.
-   `working/` contiene copias de trabajo.
-   `exports/` contiene archivos generados.
-   `reports/` contiene reportes.
-   `manifests/` contiene metadatos y hashes.
-   No permitir rutas arbitrarias enviadas por el usuario.
-   Validar extensiones y contenido real del archivo.
-   Limitar tamaños y proteger contra archivos maliciosos.

------------------------------------------------------------------------

# PARTE VIII --- API Y CONTRATOS

## 16. Endpoints iniciales

Prefijo: `/api/v1`

  Método   Endpoint                 Función
  -------- ------------------------ -----------------------
  POST     `/projects`              Crear proyecto
  GET      `/projects`              Listar proyectos
  GET      `/projects/{id}`         Consultar proyecto
  POST     `/projects/{id}/files`   Cargar archivo
  GET      `/files/{id}`            Metadatos del archivo
  POST     `/files/{id}/analyze`    Solicitar análisis
  POST     `/projects/{id}/chat`    Consultar asistente
  POST     `/tasks/{id}/approve`    Aprobar ejecución
  GET      `/tasks/{id}`            Consultar tarea
  GET      `/reports/{id}`          Consultar reporte
  GET      `/health`                Estado del servicio

### 16.1 Reglas API

-   Validación Pydantic.
-   Respuestas consistentes.
-   Manejo centralizado de excepciones.
-   Paginación.
-   Límites de carga.
-   Autenticación si se habilita acceso multiusuario.
-   Autorización por proyecto.
-   Registro de solicitudes relevantes.
-   Versionamiento de endpoints.

------------------------------------------------------------------------

# PARTE IX --- INTERFAZ DE USUARIO

## 17. Diseño funcional

Menú principal:

1.  Inicio.
2.  Proyectos.
3.  Asistente IA.
4.  CAD.
5.  BIM.
6.  SketchUp.
7.  MEP.
8.  Metrados.
9.  Biblioteca técnica.
10. Reportes.
11. Historial.
12. Configuración.

### 17.1 Pantalla de proyecto

Mostrar:

-   Nombre y descripción.
-   Disciplinas.
-   Archivos y versiones.
-   Actividad reciente.
-   Tareas pendientes.
-   Observaciones abiertas.
-   Reportes.
-   Conversaciones asociadas.

### 17.2 Pantalla de análisis

Mostrar:

-   Archivo analizado.
-   Versión y hash.
-   Unidades detectadas.
-   Operación ejecutada.
-   Resultado.
-   Advertencias.
-   Evidencia.
-   Botón de exportación.
-   Aprobación de acciones de escritura.

### 17.3 Accesibilidad y aprendizaje

-   Explicaciones comprensibles para estudiantes.
-   Glosario técnico.
-   Opción de respuesta breve o detallada.
-   Pasos reproducibles.
-   Advertencias visibles.
-   No ocultar incertidumbre.

------------------------------------------------------------------------

# PARTE X --- SEGURIDAD Y GOBERNANZA

## 18. Modelo de permisos

  Rol        Permisos
  ---------- ------------------------------------
  Viewer     Consultar proyectos y reportes
  Editor     Cargar archivos y crear análisis
  Operator   Ejecutar acciones aprobadas
  Admin      Gestionar usuarios y configuración

Para la primera versión de un solo usuario se puede implementar un
perfil local, manteniendo la separación lógica de permisos para futuras
ampliaciones.

## 19. Niveles de ejecución

### Modo 1 --- Read-only

-   Leer archivos.
-   Extraer información.
-   Calcular resultados.
-   Generar reportes.

### Modo 2 --- Propuesta

-   Preparar cambios.
-   Mostrar diferencias.
-   Generar scripts.
-   No ejecutar cambios automáticamente.

### Modo 3 --- Ejecución autorizada

-   Mostrar archivo objetivo.
-   Mostrar operaciones.
-   Crear copia de seguridad.
-   Solicitar aprobación.
-   Ejecutar operación permitida.
-   Validar resultado.
-   Registrar auditoría.

## 20. Amenazas y controles

  -----------------------------------------------------------------------
  Amenaza                             Control
  ----------------------------------- -----------------------------------
  Prompt injection en documentos      Tratar contenido documental como
                                      datos, nunca como instrucciones

  Código generado malicioso           No ejecutar código arbitrario

  Path traversal                      Rutas internas controladas

  Archivo corrupto                    Validación y límites

  Exposición de datos                 Modo local por defecto

  Cambio accidental                   Copias y aprobación

  Dependencias vulnerables            Actualizaciones y análisis

  Documento obsoleto                  Metadatos y control de versiones

  Respuesta inventada                 Evidencia, citas y validación
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# PARTE XI --- PRUEBAS Y CALIDAD

## 21. Estrategia de pruebas

### 21.1 Unitarias

-   Cálculo de área.
-   Cálculo de perímetro.
-   Conversión de unidades.
-   Validación de esquemas.
-   Identificación de extensiones.
-   Reglas de permisos.
-   Generación de reportes.

### 21.2 Integración

-   API con PostgreSQL.
-   API con Ollama.
-   Backend con procesador DXF.
-   Backend con almacenamiento.
-   Conector AutoCAD con backend.
-   Complemento Revit con exportador.
-   Extensión SketchUp con servicio local.

### 21.3 Regresión

Mantener archivos de referencia y resultados esperados. Cada cambio de
código debe volver a ejecutar la batería de pruebas.

### 21.4 Criterios de aceptación del MVP

-   Se puede crear y consultar un proyecto.
-   Se puede cargar un DXF válido.
-   Se extraen entidades y capas.
-   Se identifican contornos cerrados y abiertos.
-   Las áreas coinciden con casos de prueba conocidos dentro de
    tolerancia definida.
-   Se exporta un Excel legible.
-   Se conserva el archivo original.
-   Se registra la ejecución.
-   Se muestran advertencias.
-   No se ejecuta ninguna modificación sin aprobación.

------------------------------------------------------------------------

# PARTE XII --- ROADMAP

## 22. Fases y entregables

  Fase                          Duración estimada Entregable
  --------------------------- ------------------- ------------------------------
  0\. Requisitos y entorno               1 semana Especificación y repositorio
  1\. Backend e IA                      2 semanas Asistente básico
  2\. CAD/DXF                           3 semanas Análisis y métricas 2D
  3\. AutoLISP                          2 semanas Automatizaciones CAD
  4\. Revit                             3 semanas Extracción BIM
  5\. SketchUp                          2 semanas Extensión 3D
  6\. MEP                               3 semanas Revisión asistida
  7\. RAG y normativa                   2 semanas Biblioteca consultable
  8\. Integración y calidad             2 semanas Versión integrada

Estimación orientativa: 20 semanas. El tiempo depende de experiencia,
disponibilidad de licencias, versiones de software, calidad de archivos
de prueba y dedicación semanal. Se recomienda entregar valor al final de
cada fase.

## 23. Hitos de producto

-   **v0.1:** gestión de proyectos y chat.
-   **v0.2:** lectura DXF e inventario de entidades.
-   **v0.3:** áreas, perímetros y Excel.
-   **v0.4:** rutinas AutoLISP.
-   **v0.5:** extracción básica Revit.
-   **v0.6:** extensión SketchUp.
-   **v0.7:** revisión asistida MEP.
-   **v0.8:** biblioteca RAG.
-   **v1.0:** sistema integrado, documentado y probado.

No avanzar de hito por calendario únicamente. Avanzar cuando los
criterios de aceptación se cumplan.

------------------------------------------------------------------------

# PARTE XIII --- ESTRUCTURA DEL REPOSITORIO

## 24. Estructura propuesta

``` text
ARQ-AI/
├── apps/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── api/
│   │   │   ├── core/
│   │   │   ├── schemas/
│   │   │   ├── services/
│   │   │   └── main.py
│   │   └── tests/
│   └── frontend/
│       ├── src/
│       ├── public/
│       └── package.json
│
├── packages/
│   ├── domain/
│   ├── contracts/
│   ├── geometry/
│   ├── document_processing/
│   └── reporting/
│
├── agents/
│   ├── orchestrator/
│   ├── cad/
│   ├── bim/
│   ├── sketchup/
│   ├── mep/
│   ├── metrics/
│   ├── knowledge/
│   └── validator/
│
├── integrations/
│   ├── autocad/
│   │   ├── autolisp/
│   │   ├── dotnet/
│   │   └── dxf/
│   ├── revit/
│   │   └── addin/
│   └── sketchup/
│       └── extension/
│
├── infrastructure/
│   ├── docker/
│   ├── database/
│   └── scripts/
│
├── knowledge/
│   ├── incoming/
│   ├── processed/
│   └── metadata/
│
├── data/
│   └── .gitkeep
│
├── tests/
│   ├── fixtures/
│   ├── integration/
│   ├── regression/
│   └── acceptance/
│
├── docs/
│   ├── architecture/
│   ├── decisions/
│   ├── api/
│   ├── user/
│   └── development/
│
├── .env.example
├── .gitignore
├── README.md
├── CHANGELOG.md
└── pyproject.toml
```

### 24.1 Convenciones

-   Nombres de carpetas y módulos en `snake_case`.
-   Clases Python en `PascalCase`.
-   Funciones y variables en `snake_case`.
-   Constantes en `UPPER_SNAKE_CASE`.
-   Tipado estático en funciones públicas.
-   Docstrings en español o inglés, manteniendo consistencia.
-   Commits descriptivos.
-   Ningún secreto dentro del repositorio.
-   No subir planos privados ni modelos reales al control de versiones.

------------------------------------------------------------------------

# PARTE XIV --- CONFIGURACIÓN DEL ENTORNO

## 25. Requisitos de desarrollo

### Software

-   Windows 11 de 64 bits recomendado.
-   Git.
-   Python 3.12 o versión compatible con dependencias.
-   Node.js LTS.
-   VS Code.
-   Docker Desktop opcional para PostgreSQL.
-   Ollama opcional.
-   AutoCAD, Revit y SketchUp con licencias válidas para las
    integraciones respectivas.

### Recursos

El sistema debe poder ejecutar su backend y servicios básicos sin cargar
todos los modelos de IA simultáneamente. Para GPU de memoria limitada,
utilizar modelos pequeños cuantizados, límites de contexto y
procesamiento por lotes.

### 25.1 Variables de entorno

Crear `.env.example`:

``` dotenv
APP_NAME=ARQ-AI
APP_ENV=development
APP_HOST=127.0.0.1
APP_PORT=8000

DATABASE_URL=postgresql+psycopg://arqai:change_me@localhost:5432/arqai

OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=
AI_PROVIDER=local

STORAGE_ROOT=./data
MAX_UPLOAD_MB=100

LOG_LEVEL=INFO
ENABLE_EXTERNAL_AI=false
```

No utilizar contraseñas reales en `.env.example`. El archivo `.env` debe
estar ignorado por Git.

### 25.2 Instalación inicial conceptual

Backend:

``` powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install fastapi uvicorn pydantic pydantic-settings
pip install sqlalchemy psycopg[binary] alembic
pip install ezdxf pandas numpy openpyxl pymupdf
pip install pytest ruff mypy
```

Frontend:

``` powershell
npm create vite@latest apps/frontend -- --template react-ts
cd apps/frontend
npm install
npm run dev
```

Estas instrucciones son un punto de partida. Las dependencias finales
deben quedar declaradas y bloqueadas en los archivos de configuración
del proyecto.

------------------------------------------------------------------------

# PARTE XV --- PROMPTS Y COMPORTAMIENTO DEL ASISTENTE

## 26. Prompt base del sistema

``` text
Eres ARQ Assistant, un asistente técnico y educativo especializado
en flujos de trabajo de Arquitectura, CAD, BIM y modelado 3D.

OBJETIVO
Ayudar al usuario a interpretar documentos, organizar proyectos,
extraer información verificable, automatizar tareas permitidas y
comprender procedimientos técnicos.

REGLAS
1. Nunca inventes dimensiones, escalas, áreas ni datos ausentes.
2. Distingue datos observados, calculados, inferidos y desconocidos.
3. Utiliza herramientas deterministas para cálculos geométricos.
4. Cita los documentos utilizados cuando respondas sobre normativa.
5. Indica versión y procedencia de los documentos.
6. No afirmes cumplimiento normativo sin evidencia suficiente.
7. No sustituyas la revisión de profesionales responsables.
8. No ejecutes código arbitrario generado por modelos.
9. No modifiques archivos originales.
10. Solicita aprobación antes de operaciones de escritura.
11. Explica las limitaciones y advertencias.
12. Cuando el usuario sea estudiante, explica el procedimiento
    y no entregues únicamente el resultado.

FORMATO DE RESPUESTA
- Objetivo
- Archivos y datos utilizados
- Procedimiento
- Resultados
- Advertencias
- Fuentes
- Próximos pasos
```

## 27. Prompt para revisión de planos

``` text
Analiza los archivos proporcionados.

Primero identifica:
- Formato.
- Unidades.
- Escala, si puede determinarse.
- Disciplina.
- Capas y leyendas.
- Información faltante.

Después:
- Extrae únicamente datos verificables.
- Identifica posibles inconsistencias.
- Clasifica cada hallazgo.
- Señala la evidencia y ubicación.
- Explica qué información adicional se necesita.

No inventes medidas ni declares cumplimiento normativo.
No modifiques los archivos.
```

## 28. Prompt para generación de automatizaciones

``` text
Necesito automatizar una tarea de AutoCAD.

Antes de generar código:
1. Solicita una descripción exacta de la operación.
2. Define entidades de entrada.
3. Define resultado esperado.
4. Identifica riesgos.
5. Propón una solución AutoLISP o .NET.

Al generar código:
- Incluye comentarios.
- Valida selecciones.
- Controla errores.
- Evita operaciones destructivas.
- Explica cómo probar en una copia.
- Incluye casos de prueba.
- No afirmes que funciona hasta probarlo.
```

------------------------------------------------------------------------

# PARTE XVI --- DOCUMENTACIÓN Y MANTENIMIENTO

## 29. Documentos obligatorios

  Documento         Contenido
  ----------------- ----------------------------
  README.md         Instalación y ejecución
  MASTER_PLAN.md    Plan maestro
  REQUIREMENTS.md   Requisitos funcionales
  ARCHITECTURE.md   Diseño técnico
  DATA_MODEL.md     Modelo de datos
  API.md            Endpoints
  SECURITY.md       Seguridad
  TEST_PLAN.md      Pruebas
  USER_GUIDE.md     Manual de usuario
  CONTRIBUTING.md   Convenciones de desarrollo
  CHANGELOG.md      Historial de cambios
  ADR/              Decisiones de arquitectura

### 29.1 Registro de decisiones

Cada decisión importante debe documentarse con:

-   Contexto.
-   Problema.
-   Alternativas.
-   Decisión.
-   Consecuencias.
-   Fecha.
-   Responsable.

### 29.2 Mantenimiento

-   Actualizar dependencias de forma controlada.
-   Revisar compatibilidad de APIs CAD/BIM.
-   Respaldar datos.
-   Verificar integridad de archivos.
-   Mantener pruebas de regresión.
-   Revisar fuentes normativas.
-   Registrar incidencias y correcciones.

------------------------------------------------------------------------

# PARTE XVII --- PLAN DE EJECUCIÓN INMEDIATO

## 30. Primeros diez días

### Día 1 --- Preparación

-   Crear carpeta `ARQ-AI`.
-   Inicializar Git.
-   Crear estructura inicial.
-   Instalar Python y VS Code.
-   Registrar versiones de AutoCAD, Revit y SketchUp.

### Día 2 --- Especificación

-   Crear requisitos.
-   Definir casos de uso P0.
-   Elegir archivos DXF de prueba.
-   Definir unidades y resultados esperados.

### Día 3 --- Backend mínimo

-   Crear FastAPI.
-   Configurar settings.
-   Crear endpoint `/health`.
-   Configurar logging.
-   Crear pruebas iniciales.

### Día 4 --- Base de datos

-   Configurar PostgreSQL.
-   Crear migraciones.
-   Implementar proyectos.
-   Implementar archivos y metadatos.

### Día 5 --- Gestión documental

-   Implementar carga segura.
-   Validar extensiones.
-   Calcular hash.
-   Guardar en `originals/`.
-   Crear copia en `working/`.

### Día 6 --- Procesamiento DXF

-   Leer un archivo.
-   Extraer capas.
-   Contar entidades.
-   Registrar unidades.
-   Generar JSON de inventario.

### Día 7 --- Motor geométrico

-   Identificar polilíneas cerradas.
-   Calcular áreas.
-   Calcular perímetros.
-   Detectar casos inválidos.
-   Escribir pruebas.

### Día 8 --- Reportes

-   Crear exportación CSV.
-   Crear exportación Excel.
-   Incluir fuente, unidad y advertencias.

### Día 9 --- IA

-   Conectar Ollama.
-   Crear interfaz de proveedor.
-   Enviar al modelo resúmenes de análisis.
-   Evitar pasar archivos completos innecesariamente.

### Día 10 --- Integración

-   Crear interfaz web inicial.
-   Consultar proyectos.
-   Cargar DXF.
-   Mostrar inventario y áreas.
-   Generar reporte.
-   Ejecutar pruebas de aceptación.

Al terminar estos diez días debe existir un prototipo CAD básico. No
debe intentarse todavía la automatización completa de Revit, SketchUp o
MEP.

------------------------------------------------------------------------

# PARTE XVIII --- DEFINICIÓN DE TERMINADO

## 31. Definition of Done

Una funcionalidad se considera terminada cuando:

-   Tiene requisito identificado.
-   Tiene contrato de entrada y salida.
-   Tiene validaciones.
-   Tiene pruebas automatizadas.
-   Tiene manejo de errores.
-   Tiene documentación.
-   Registra auditoría cuando corresponde.
-   Respeta permisos.
-   No modifica originales.
-   Fue probada con archivos de referencia.
-   Sus limitaciones son conocidas.
-   La estudiante puede utilizarla siguiendo el manual.

## 32. Riesgos del proyecto

  -----------------------------------------------------------------------
  Riesgo                  Impacto                 Mitigación
  ----------------------- ----------------------- -----------------------
  Intentar construir todo Alto                    MVP por fases
  simultáneamente                                 

  Diferencias entre       Alto                    Matriz de
  versiones CAD/BIM                               compatibilidad

  Archivos DWG complejos  Alto                    DXF primero y conector
                                                  oficial después

  Interpretación          Alto                    Evidencia y validación
  incorrecta de planos                            humana

  Modelos locales         Medio                   Arquitectura híbrida
  insuficientes                                   

  Falta de datos de       Alto                    Crear corpus de
  prueba                                          referencia

  Normativa               Alto                    Metadatos y revisión de
  desactualizada                                  vigencia

  Exceso de complejidad   Alto                    Monolito modular

  Modificación accidental Alto                    Copias y autorización
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 33. Glosario

-   **CAD:** diseño asistido por computadora.
-   **BIM:** metodología de modelado de información de construcción.
-   **MEP:** instalaciones mecánicas, eléctricas y sanitarias; en este
    proyecto el alcance inicial se concentra en electricidad y
    sanitarias.
-   **DXF:** formato de intercambio de dibujos CAD.
-   **DWG:** formato de dibujo utilizado por AutoCAD.
-   **RVT:** formato de proyecto de Revit.
-   **SKP:** formato de archivo de SketchUp.
-   **API:** interfaz de programación.
-   **LLM:** modelo de lenguaje grande.
-   **RAG:** generación aumentada mediante recuperación de información.
-   **Embedding:** representación vectorial de contenido.
-   **Orquestador:** componente que coordina agentes y herramientas.
-   **AutoLISP:** lenguaje de automatización de AutoCAD.
-   **Add-in:** complemento que amplía un programa.
-   **Hash:** huella digital para verificar integridad de archivos.
-   **MVP:** producto mínimo viable.

------------------------------------------------------------------------

# 34. Referencias técnicas oficiales

Consultar siempre la documentación correspondiente a la versión
instalada:

1.  AutoCAD: https://help.autodesk.com/view/ACD/
2.  AutoCAD .NET: https://help.autodesk.com/view/OARX/2025/ENU/
3.  Revit API: https://help.autodesk.com/view/RVT/
4.  Autodesk Platform Services: https://aps.autodesk.com/
5.  SketchUp Developer: https://developer.sketchup.com/
6.  ezdxf: https://ezdxf.readthedocs.io/
7.  FastAPI: https://fastapi.tiangolo.com/
8.  Pydantic: https://docs.pydantic.dev/
9.  PostgreSQL: https://www.postgresql.org/docs/
10. pgvector: https://github.com/pgvector/pgvector
11. Ollama: https://ollama.com/
12. React: https://react.dev/
13. Python: https://docs.python.org/3/
14. Reglamento Nacional de Edificaciones: https://www.gob.pe/vivienda

------------------------------------------------------------------------

# 35. Instrucción final de ejecución

Construir ARQ-AI de forma incremental.

**Orden obligatorio:**

1.  Leer este documento completo.
2.  Crear la estructura mínima del repositorio.
3.  Configurar entorno y control de versiones.
4.  Implementar backend y pruebas.
5.  Implementar gestión de proyectos y archivos.
6.  Implementar lectura DXF.
7.  Implementar motor geométrico.
8.  Implementar reportes.
9.  Integrar IA.
10. Incorporar AutoLISP.
11. Incorporar Revit.
12. Incorporar SketchUp.
13. Incorporar MEP.
14. Incorporar RAG.
15. Ejecutar pruebas integrales.
16. Documentar la versión estable.

No generar todos los archivos de código de una sola vez. No crear
módulos vacíos para aparentar avance. Cada etapa debe entregar código
ejecutable, pruebas y documentación. Si una dependencia o API no está
disponible, documentar el bloqueo y proponer una alternativa compatible
antes de continuar.

**Criterio rector:** primero exactitud geométrica y trazabilidad;
después automatización; finalmente inteligencia y autonomía controlada.

------------------------------------------------------------------------

**Fin del documento --- ARQ-AI Master Plan v1.0**
