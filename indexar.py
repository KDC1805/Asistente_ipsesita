"""Indexador semántico local de documentos de Super_ips."""
import hashlib, json, math, os, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parent / "documentos"
INDICE = Path(__file__).resolve().parent / ".indice_semantico.json"
MODELO_EMBEDDING = os.getenv("EMBEDDING_MODEL", "embeddinggemma:latest")
OLLAMA_EMBED_URL = os.getenv("OLLAMA_EMBED_URL", "http://127.0.0.1:11434/api/embed")
TAMANO_FRAGMENTO = int(os.getenv("TAMANO_FRAGMENTO", "1200"))
SOLAPAMIENTO = int(os.getenv("SOLAPAMIENTO", "150"))


def sha256(ruta):
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def _fragmentar(texto, fuente, ubicacion):
    texto = re.sub(r"\s+", " ", texto).strip()
    if not texto:
        return []
    paso = max(1, TAMANO_FRAGMENTO - SOLAPAMIENTO)
    return [{"texto": texto[inicio:inicio + TAMANO_FRAGMENTO], "documento": fuente,
             "ubicacion": ubicacion}
            for inicio in range(0, len(texto), paso)]


def extraer_fragmentos(ruta):
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        salida = []
        for numero, pagina in enumerate(PdfReader(ruta).pages, 1):
            salida += _fragmentar(pagina.extract_text() or "", ruta.name, f"página {numero}")
        return salida
    if ext == ".docx":
        from docx import Document
        salida = []
        for numero, parrafo in enumerate(Document(ruta).paragraphs, 1):
            salida += _fragmentar(parrafo.text, ruta.name, f"párrafo {numero}")
        return salida
    if ext == ".xlsx":
        from openpyxl import load_workbook
        libro = load_workbook(ruta, read_only=True, data_only=True)
        salida = []
        for hoja in libro.worksheets:
            encabezados = [str(x.value or "") for x in next(hoja.iter_rows())]
            acumulado, filas = [], []
            for numero, fila in enumerate(hoja.iter_rows(min_row=2, values_only=True), 2):
                texto = " | ".join(f"{encabezados[i]}: {valor}" for i, valor in enumerate(fila)
                                   if i < len(encabezados) and valor is not None)
                if texto:
                    filas.append(numero); acumulado.append(texto)
                if sum(len(x) for x in acumulado) >= TAMANO_FRAGMENTO:
                    salida += _fragmentar("\n".join(acumulado), ruta.name,
                                         f"hoja {hoja.title}, filas {filas[0]}-{filas[-1]}")
                    acumulado, filas = [], []
            if acumulado:
                salida += _fragmentar("\n".join(acumulado), ruta.name,
                                     f"hoja {hoja.title}, filas {filas[0]}-{filas[-1]}")
        libro.close(); return salida
    return []


def _embeddings(textos):
    request = Request(OLLAMA_EMBED_URL,
        data=json.dumps({"model": MODELO_EMBEDDING, "input": textos}).encode(),
        headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode())["embeddings"]


def actualizar_indice_semantico():
    rutas = [r for r in sorted(BASE.iterdir()) if r.suffix.lower() in {".xlsx", ".docx", ".pdf"}]
    documentos = [{"archivo": r.name, "sha256": sha256(r)} for r in rutas]
    anterior = json.loads(INDICE.read_text(encoding="utf-8")) if INDICE.exists() else {}
    if anterior.get("documentos") == documentos and anterior.get("fragmentos"):
        return INDICE
    fragmentos = []
    for ruta in rutas:
        fragmentos.extend(extraer_fragmentos(ruta))
    for inicio in range(0, len(fragmentos), 32):
        lote = fragmentos[inicio:inicio + 32]
        for fragmento, vector in zip(lote, _embeddings([x["texto"] for x in lote])):
            fragmento["embedding"] = vector
    indice = {"actualizado": datetime.now(timezone.utc).isoformat(), "modelo": MODELO_EMBEDDING,
              "tamano_fragmento": TAMANO_FRAGMENTO, "solapamiento": SOLAPAMIENTO,
              "documentos": documentos, "fragmentos": fragmentos}
    INDICE.write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    return INDICE


def _distancia(a, b):
    producto = sum(x * y for x, y in zip(a, b))
    norma_a = math.sqrt(sum(x * x for x in a)); norma_b = math.sqrt(sum(y * y for y in b))
    return 1 - producto / (norma_a * norma_b) if norma_a and norma_b else 1.0


def buscar(pregunta, top_k=None, distancia_maxima=None):
    if not INDICE.exists():
        return []
    indice = json.loads(INDICE.read_text(encoding="utf-8"))
    vector = _embeddings([pregunta])[0]
    limite = float(distancia_maxima or os.getenv("DISTANCIA_MAXIMA", "0.55"))
    cantidad = int(top_k or os.getenv("FRAGMENTOS_MAXIMOS", "4"))
    resultados = []
    for fragmento in indice["fragmentos"]:
        distancia = _distancia(vector, fragmento["embedding"])
        if distancia <= limite: resultados.append({**fragmento, "distancia": distancia})
    return sorted(resultados, key=lambda x: x["distancia"])[:cantidad]


if __name__ == "__main__":
    print("Índice semántico:", actualizar_indice_semantico())
