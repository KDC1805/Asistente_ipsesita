"""Evalúa las preguntas de prueba y genera resultados.md."""
import csv
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("GEMMA_ENABLED", "false")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ipsesita import responder, AYUDA, NO

BASE = Path(__file__).resolve().parent
CSV = BASE / "preguntas_prueba.csv"
SALIDA = BASE / "resultados.md"
OTRAS = [
    "¿Cuál es la capital de Francia?",
    "¿Qué temperatura hará mañana en Bogotá?",
    "¿Quién ganó el último mundial de fútbol?",
]


def normal(texto):
    return re.sub(r"\s+", " ", str(texto).lower()).strip()


def evaluar_documentales():
    resultados = []
    with CSV.open(encoding="cp1252", newline="") as archivo:
        for fila in csv.DictReader(archivo, delimiter=";"):
            inicio = time.perf_counter()
            respuesta = responder(fila["pregunta"])
            segundos = time.perf_counter() - inicio
            fuente = fila["fuente_esperada"].split(";")[0].split(" - ")[0].strip()
            fuente_correcta = fuente.lower() in respuesta.lower()
            esperado = normal(fila["respuesta_esperada"])
            respuesta_correcta = esperado in normal(respuesta)
            estado = "correcta" if respuesta_correcta else ("parcial" if fuente_correcta else "incorrecta")
            resultados.append((fila["pregunta"], estado, fuente_correcta, segundos))
    return resultados


def evaluar_rechazos():
    datos = []
    for pregunta in OTRAS:
        inicio = time.perf_counter()
        respuesta = responder(pregunta)
        segundos = time.perf_counter() - inicio
        rechazo = respuesta == AYUDA or respuesta == NO or respuesta.startswith("No logré") or respuesta.startswith("No hay datos")
        datos.append((pregunta, rechazo, segundos))
    return datos


def main():
    documentales = evaluar_documentales()
    rechazos = evaluar_rechazos()
    correctas = sum(estado == "correcta" for _, estado, _, _ in documentales)
    parciales = sum(estado == "parcial" for _, estado, _, _ in documentales)
    incorrectas = sum(estado == "incorrecta" for _, estado, _, _ in documentales)
    fuentes = sum(fuente for _, _, fuente, _ in documentales)
    rechazadas = sum(rechazo for _, rechazo, _ in rechazos)
    tiempos = [t for *_, t in documentales] + [t for _, _, t in rechazos]
    promedio = sum(tiempos) / len(tiempos)
    filas = ["| Pregunta | Estado | Documento correcto | Segundos |", "|---|---|---:|---:|"]
    filas += [f"| {p} | {e} | {'Sí' if f else 'No'} | {t:.3f} |" for p, e, f, t in documentales]
    filas += ["", "## Resumen", f"- Documentos correctos: **{fuentes}/{len(documentales)}**.",
              f"- Respuestas correctas: **{correctas}**; parciales: **{parciales}**; incorrectas: **{incorrectas}**.",
              f"- Preguntas fuera de tema rechazadas: **{rechazadas}/{len(rechazos)}**.",
              f"- Tiempo promedio: **{promedio:.3f} segundos**.",
              "- Conclusión: mantener el código documental como fuente de verdad; revisar manualmente los casos parciales o incorrectos antes de entregar."]
    SALIDA.write_text("# Evaluación de Ipsesita\n\n" + "\n".join(filas) + "\n", encoding="utf-8")
    print(SALIDA)


if __name__ == "__main__":
    main()
