"""Empaqueta la extension Ruby de SketchUp en un archivo .rbz instalable.

Uso:
    python scripts/package_sketchup.py
    python scripts/package_sketchup.py --output dist/arq_ai.rbz

El archivo .rbz es un ZIP con ``arq_ai.rb`` y la carpeta ``arq_ai/`` en la raiz,
listo para instalar en SketchUp mediante Window -> Extension Manager.
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTENSION_DIR = ROOT / "integrations" / "sketchup" / "extension"
DEFAULT_OUTPUT = ROOT / "dist" / "arq_ai.rbz"
EXCLUDED_NAMES = {"README.md", ".gitkeep"}


def package_extension(
    source_dir: Path = EXTENSION_DIR, output_path: Path = DEFAULT_OUTPUT
) -> tuple[Path, list[str]]:
    """Genera un archivo ``.rbz`` determinista con los archivos de la extension."""
    if not (source_dir / "arq_ai.rb").is_file():
        raise FileNotFoundError(f"No se encontro arq_ai.rb en {source_dir}")

    files = sorted(
        path
        for path in source_dir.rglob("*")
        if path.is_file()
        and path.name not in EXCLUDED_NAMES
        and not path.name.startswith(".")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    archived: list[str] = []
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            arcname = path.relative_to(source_dir).as_posix()
            zf.write(path, arcname=arcname)
            archived.append(arcname)
    return output_path, archived


def main() -> int:
    parser = argparse.ArgumentParser(description="Empaqueta la extension SketchUp (.rbz).")
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Ruta de salida del archivo .rbz (por defecto dist/arq_ai.rbz).",
    )
    args = parser.parse_args()
    output, archived = package_extension(output_path=Path(args.output))
    print(f"Extension empaquetada: {output} ({len(archived)} archivos)")
    for entry in archived:
        print(f"  - {entry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
