"""Validacion de extensiones y contenido real de archivos."""

from pathlib import Path, PurePosixPath

from app.core.errors import InvalidInputError, UnsupportedMediaTypeError

# Lista permitida inicial (MVP DXF). Se ampliara por fase con validacion propia.
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".dxf": "image/vnd.dxf",
}


def sanitize_filename(raw_filename: str | None) -> str:
    """Elimina componentes de ruta enviados por el cliente."""
    if not raw_filename:
        raise InvalidInputError("El archivo no tiene nombre")
    normalized = raw_filename.replace("\\", "/")
    name = PurePosixPath(normalized).name.strip()
    if not name or name in {".", ".."}:
        raise InvalidInputError("Nombre de archivo invalido")
    if len(name) > 255:
        raise InvalidInputError("El nombre de archivo es demasiado largo")
    return name


def validate_extension(filename: str) -> tuple[str, str]:
    """Devuelve ``(extension, media_type)`` o lanza 415 si no esta permitida."""
    extension = Path(filename).suffix.lower()
    media_type = ALLOWED_EXTENSIONS.get(extension)
    if media_type is None:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise UnsupportedMediaTypeError(
            f"Extension no permitida. Extensiones aceptadas: {allowed}",
            details={"extension": extension or None},
        )
    return extension, media_type


def validate_file_content(path: Path, extension: str) -> None:
    """Valida que el contenido real corresponda a la extension declarada."""
    if extension == ".dxf":
        _validate_dxf(path)
        return
    raise UnsupportedMediaTypeError("Extension no permitida", details={"extension": extension})


def _validate_dxf(path: Path) -> None:
    """Comprueba que el archivo sea un DXF legible por ezdxf."""
    path_size = path.stat().st_size
    if path_size == 0:
        raise InvalidInputError("El archivo esta vacio")

    with path.open("rb") as handle:
        head = handle.read(22)

    if head.startswith(b"AutoCAD Binary DXF"):
        # ezdxf.readfile no soporta DXF binario; se rechaza con mensaje claro.
        raise InvalidInputError(
            "El DXF binario no es compatible; guarde el dibujo como DXF ASCII"
        )

    if b"\x00" in path.read_bytes()[:4096]:
        raise InvalidInputError("El contenido del archivo no corresponde a un DXF de texto")

    import ezdxf

    try:
        doc = ezdxf.readfile(path)
    except Exception as exc:  # ezdxf lanza distintos errores segun el dano
        raise InvalidInputError("El contenido del archivo no es un DXF valido") from exc

    if doc.dxfversion is None:
        raise InvalidInputError("El DXF no declara una version valida")
