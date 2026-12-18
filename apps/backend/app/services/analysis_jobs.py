"""Cola en proceso para ejecutar analisis DXF fuera del ciclo HTTP.

El prototipo usa un ``ThreadPoolExecutor`` acotado por
``ANALYSIS_MAX_WORKERS``. Las tareas se persisten antes de encolarse y la
interfaz consulta su estado con ``GET /api/v1/tasks/{id}``. Si el proceso se
reinicia, ``recover_interrupted_tasks`` marca las tareas activas como
fallidas; no se pierde trazabilidad ni quedan tareas colgadas.
"""

import logging
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.services.analysis import run_analysis_task
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)


class AnalysisJobRunner:
    """Gestiona trabajos de analisis y sus eventos de cancelacion cooperativa."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        storage: ProjectStorage,
        settings: Settings,
    ) -> None:
        self._session_factory = session_factory
        self._storage = storage
        self._settings = settings
        self._lock = threading.Lock()
        self._cancels: dict[uuid.UUID, threading.Event] = {}
        self._closed = False
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, settings.analysis_max_workers),
            thread_name_prefix="arqai-analysis",
        )

    def submit(self, task_id: uuid.UUID) -> None:
        """Encola una tarea ya persistida en estado ``pending``."""
        with self._lock:
            if self._closed:
                raise RuntimeError("La cola de analisis esta cerrada")
            event = threading.Event()
            self._cancels[task_id] = event
        try:
            self._executor.submit(self._run, task_id, event)
        except Exception:
            with self._lock:
                self._cancels.pop(task_id, None)
            raise

    def request_cancel(self, task_id: uuid.UUID) -> bool:
        """Marca la cancelacion de un trabajo activo; devuelve si lo encontro."""
        with self._lock:
            event = self._cancels.get(task_id)
        if event is None:
            return False
        event.set()
        return True

    def _run(self, task_id: uuid.UUID, event: threading.Event) -> None:
        try:
            with self._session_factory() as session:
                try:
                    run_analysis_task(
                        session,
                        self._storage,
                        task_id,
                        self._settings,
                        cancel_event=event,
                    )
                except Exception:  # noqa: BLE001  (la tarea ya quedo marcada)
                    session.rollback()
                    logger.exception("Error no controlado en la tarea de analisis %s", task_id)
        finally:
            with self._lock:
                self._cancels.pop(task_id, None)

    def shutdown(self) -> None:
        """Detiene la cola al cerrar la aplicacion y solicita cancelar lo activo."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            events = list(self._cancels.values())
        for event in events:
            event.set()
        self._executor.shutdown(wait=False, cancel_futures=True)
