"""Valida el relevo vigente y muestra el prompt que se puede copiar.

Lee docs/relevo.md desde el repositorio. Escribe solo el prompt en stdout.
Si falta una sección de contexto o el bloque de texto es inválido,
escribe el diagnóstico en stderr y termina con código distinto de cero.
"""

from pathlib import Path
import sys


DOCUMENTO = Path(__file__).resolve().parents[1] / "docs" / "relevo.md"
ENCABEZADO = "\n## Prompt para el siguiente chat\n"
SECCIONES = (
    "Estado al cierre",
    "Decisiones que conserva el siguiente chat",
    "Primer encargo técnico pendiente",
)


def extraer_prompt(documento: str) -> str:
    """Devuelve el único bloque de texto del relevo o lanza ValueError."""
    for titulo in SECCIONES:
        if f"\n## {titulo}\n" not in documento:
            raise ValueError(f"Falta la sección «{titulo}».")

    partes = documento.split(ENCABEZADO)
    if len(partes) != 2:
        raise ValueError("Debe haber una sola sección «Prompt para el siguiente chat».")
    lineas = partes[1].strip().splitlines()
    if len(lineas) < 3 or lineas[0] != "```text" or lineas[-1] != "```":
        raise ValueError("La última sección debe contener el prompt en un bloque de texto.")

    cuerpo = lineas[1:-1]
    prompt = "\n".join(cuerpo).strip()
    if not prompt or any(linea.startswith("```") for linea in cuerpo):
        raise ValueError("Escribe un solo bloque de prompt, con texto listo para copiar.")
    return prompt


def main() -> None:
    """Imprime el prompt exacto y comunica los errores de lectura o formato."""
    try:
        print(extraer_prompt(DOCUMENTO.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        sys.exit(f"docs/relevo.md: {error}")


if __name__ == "__main__":
    main()
