"""Validacion estatica y contractual de integraciones AutoLISP, Revit y SketchUp.

Estas pruebas NO ejecutan AutoCAD, Revit ni SketchUp (requieren sus licencias
en Windows); verifican integridad sintactica basica, ausencia de operaciones
destructivas o inseguras, unidades explicitas y empaquetado `.rbz`.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from scripts.package_sketchup import package_extension

ROOT = Path(__file__).resolve().parents[3]
AUTOLISP_FILE = ROOT / "integrations" / "autocad" / "autolisp" / "arqai_tools.lsp"
REVIT_DIR = ROOT / "integrations" / "revit" / "addin"
SKETCHUP_DIR = ROOT / "integrations" / "sketchup" / "extension"


def _strip_lisp_comments_and_strings(source: str) -> str:
    out: list[str] = []
    i = 0
    in_string = False
    while i < len(source):
        ch = source[i]
        if in_string:
            if ch == "\\" and i + 1 < len(source):
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == ";":
            while i < len(source) and source[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        out.append(ch)
        i += 1
    assert not in_string, "Cadena sin cerrar en AutoLISP"
    return "".join(out)


def _strip_c_comments_and_strings(source: str) -> str:
    out: list[str] = []
    i = 0
    in_string = False
    in_char = False
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if in_string:
            if ch == "\\" and i + 1 < len(source):
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if in_char:
            if ch == "\\" and i + 1 < len(source):
                i += 2
                continue
            if ch == "'":
                in_char = False
            i += 1
            continue
        if ch == "/" and nxt == "/":
            while i < len(source) and source[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < len(source) and not (source[i] == "*" and source[i + 1] == "/"):
                i += 1
            i += 2
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "'":
            in_char = True
            i += 1
            continue
        out.append(ch)
        i += 1
    assert not in_string, "Cadena sin cerrar en C#"
    assert not in_char, "Literal de caracter sin cerrar en C#"
    return "".join(out)


def test_autolisp_syntax_commands_and_safety() -> None:
    raw = AUTOLISP_FILE.read_bytes()
    assert b"\r\n" in raw, "El archivo .lsp debe usar CRLF para Windows/AutoCAD"
    text = raw.decode("ascii")  # garantiza compatibilidad sin problemas de pagina de codigos

    stripped = _strip_lisp_comments_and_strings(text)
    depth = 0
    for ch in stripped:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            assert depth >= 0, "Parentesis de cierre sin apertura en arqai_tools.lsp"
    assert depth == 0, f"Parentesis desbalanceados en arqai_tools.lsp: {depth}"

    expected_commands = [
        "ARQ-INFO",
        "ARQ-LAYERS",
        "ARQ-AREAS",
        "ARQ-ROOMS",
        "ARQ-OPEN",
        "ARQ-DUP",
        "ARQ-EXPORT",
        "ARQ-REPORT",
    ]
    for command in expected_commands:
        assert f"(defun c:{command} " in text, f"Falta el comando AutoLISP {command}"

    assert '(getvar "INSUNITS")' in text
    assert "unitless" in text
    for forbidden in ("entdel", "entmod", "entmake", "_.erase", "_.purge", "_.qsave", "OVERKILL"):
        assert forbidden.lower() not in stripped.lower(), f"Patron destructivo: {forbidden}"


def test_revit_addin_xml_readonly_and_structure() -> None:
    csproj = ET.parse(REVIT_DIR / "ArqAi.RevitAddin.csproj").getroot()
    assert csproj.attrib.get("Sdk") == "Microsoft.NET.Sdk"

    addin = ET.parse(REVIT_DIR / "ArqAi.RevitAddin.addin").getroot()
    full_class = addin.findtext("./AddIn/FullClassName")
    assert full_class == "ArqAi.RevitAddin.ExtractCommand"
    assembly = addin.findtext("./AddIn/Assembly")
    assert assembly == "ArqAi.RevitAddin.dll"

    cs_files = sorted(REVIT_DIR.glob("*.cs"))
    assert len(cs_files) >= 4
    combined = ""
    for path in cs_files:
        text = path.read_text(encoding="utf-8")
        cleaned = _strip_c_comments_and_strings(text)
        assert cleaned.count("{") == cleaned.count("}"), f"Llaves desbalanceadas en {path.name}"
        assert cleaned.count("(") == cleaned.count(")"), f"Parentesis desbalanceados en {path.name}"
        combined += "\n" + text

    assert "TransactionMode.ReadOnly" in combined
    assert "TransactionMode.Manual" not in combined
    assert "new Transaction(" not in combined
    assert "OST_Rooms" in combined
    assert "OST_Doors" in combined
    assert "OST_Windows" in combined
    assert "EmptyParameters" in combined
    assert "UnitUtils.ConvertFromInternalUnits" in combined


def test_sketchup_extension_security_units_and_rbz(tmp_path: Path) -> None:
    rb_files = [
        SKETCHUP_DIR / "arq_ai.rb",
        *sorted((SKETCHUP_DIR / "arq_ai").glob("*.rb")),
    ]
    assert len(rb_files) == 5
    assert (SKETCHUP_DIR / "arq_ai" / "dialog.html").is_file()

    forbidden_patterns = [
        r"\beval\s*\(",
        r"\binstance_eval\b",
        r"\bclass_eval\b",
        r"\bmodule_eval\b",
        r"\bsystem\s*\(",
        r"\bIO\.popen\b",
        r"\bNet::HTTP\b",
        r"`[^`]+`",
    ]
    for path in rb_files:
        text = path.read_text(encoding="utf-8")
        for pattern in forbidden_patterns:
            assert re.search(pattern, text) is None, (
                f"Patron inseguro {pattern} encontrado en {path.name}"
            )

    extractor = (SKETCHUP_DIR / "arq_ai" / "extractor.rb").read_text(encoding="utf-8")
    assert "UnitsOptions" in extractor
    assert "LengthUnit" in extractor
    assert "INCH_TO_METER = 0.0254" in extractor

    array_tool = (SKETCHUP_DIR / "arq_ai" / "array_tool.rb").read_text(encoding="utf-8")
    assert "MAX_COPIES" in array_tool
    assert "start_operation" in array_tool
    assert "commit_operation" in array_tool
    assert "abort_operation" in array_tool

    rbz_path, archived = package_extension(output_path=tmp_path / "arq_ai.rbz")
    assert rbz_path.is_file()
    assert "arq_ai.rb" in archived
    assert "arq_ai/main.rb" in archived
    assert "arq_ai/extractor.rb" in archived
    assert "arq_ai/exporter.rb" in archived
    assert "arq_ai/array_tool.rb" in archived
    assert "arq_ai/dialog.html" in archived
    assert "README.md" not in archived
    with zipfile.ZipFile(rbz_path, "r") as zf:
        assert zf.testzip() is None
