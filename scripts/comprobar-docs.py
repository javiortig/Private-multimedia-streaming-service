#!/usr/bin/env python3
"""Comprueba la documentación básica de los archivos fuente del repositorio.

Lee el código versionado y los archivos nuevos visibles para Git. Informa
de docstrings o cabeceras ausentes con archivo y línea. Devuelve 0 cuando
todos los archivos comprobados cumplen, o 1 si hay incidencias.
"""

import ast
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEFINITIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
PYTHON_SHEBANG = re.compile(r"(?:[/\s])python[0-9.]*(?:\s|$)")


def sources() -> list[Path]:
    """Devuelve las rutas fuente presentes en la copia de trabajo, relativas al repo."""
    entries = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    paths = {Path(os.fsdecode(entry)) for entry in entries.split(b"\0") if entry}
    return sorted(
        path for path in paths
        if (ROOT / path).is_file()
        and (path.suffix in {".py", ".sh"}
             or path.name == "Makefile"
             or (path.name.startswith("compose.") and path.suffix in {".yaml", ".yml"})
             or (path.parts[0] == "scripts" and not path.suffix))
    )


def python_findings(path: Path, source: str) -> list[str]:
    """Devuelve las incidencias de sintaxis o docstrings ausentes del archivo."""
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return [f"{path}:{exc.lineno or 1}: {exc.msg}"]

    findings = []
    if not (ast.get_docstring(tree) or "").strip():
        findings.append(f"{path}:1: falta el docstring del módulo")
    for node in ast.walk(tree):
        if isinstance(node, DEFINITIONS) and not (ast.get_docstring(node) or "").strip():
            findings.append(f"{path}:{node.lineno}: falta el docstring de {node.name}")
    return findings


def main() -> int:
    """Comprueba el inventario de Git e imprime las incidencias sin ejecutar el código."""
    paths = sources()
    findings = []
    for path in paths:
        try:
            source = (ROOT / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            findings.append(f"{path}:1: no se pudo leer el archivo ({exc})")
            continue
        lines = source.splitlines()
        first = lines[0] if lines else ""
        has_shebang = first.startswith("#!")
        if path.suffix == ".py" or (has_shebang and PYTHON_SHEBANG.search(first)):
            findings.extend(python_findings(path, source))
        else:
            # La cabecera de un script empieza inmediatamente después del shebang.
            index = int(has_shebang)
            if len(lines) <= index or not lines[index].startswith("# ") or not lines[index][2:].strip():
                findings.append(f"{path}:{index + 1}: falta la cabecera de documentación")

    if findings:
        print("\n".join(findings), file=sys.stderr)
        return 1
    print(f"Documentación básica presente en {len(paths)} archivos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
