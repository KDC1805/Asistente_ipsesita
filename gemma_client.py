"""Adaptador opcional para interpretar preguntas con Gemma vía Ollama local."""
import json
import os
from urllib.request import Request, urlopen


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
GEMMA_MODEL = os.getenv("GEMMA_MODEL", "gemma3:4b")
FUENTES = (
    "CARTERA 2018 INFORME.xlsx, cartera_eps.xlsx, FTRIN.xlsx, "
    "pagos RBT 23-10-2018.xlsx, F-GD-02 V5 ACTA DE REUNION ....docx y "
    "2019-COMUNICACIÓN EXTERNA.pdf"
)


def interpretar_pregunta(pregunta: str) -> str | None:
    """Devuelve una reformulación breve; no genera respuestas ni datos."""
    prompt = (
        "Eres un clasificador de consultas para Ipsesita, un agente cuyos datos están en "
        f"estos documentos de Super_ips: {FUENTES}. No respondas la pregunta y no inventes datos. "
        "Tu única función es identificar la intención semántica y conservar las entidades. "
        "Devuelve únicamente una reformulación en español que conserve nombres, números, "
        "facturas, fechas y porcentajes, usando una de estas intenciones conocidas:\n"
        "- saldo de cliente, departamento, usuario o vendedor\n"
        "- conteo o promedio de clientes, facturas o cartera\n"
        "- factura con mayor/menor saldo o pago\n"
        "- pagos RBT cruzados o pendientes por aplicar\n"
        "- radicado o fecha de pago de una factura\n"
        "- ajustes de facturación, fórmula médica, copagos, cajas, unidades, portabilidad o LMA\n"
        "- morosidad, oficio de cobro, cierre de servicios o proyección de pagos\n"
        "- saludo o conversación breve\n"
        "Usa estas equivalencias del dominio: cartera=saldo=deuda=morosidad; "
        "pago=pagado=legalizado=consignado=recuperado; factura=comprobante=documento; "
        "cliente=entidad=EPS; usuario=afiliado; vendedor=responsable; "
        "departamento=territorio; oficio=carta=notificación=comunicación; "
        "pendiente=no aplicado=no cruzado; promedio=media; cantidad=número=cuántos; "
        "mayor=más alto=máximo y menor=más bajo=mínimo.\n"
        "Ejemplos: 'que factura tiene el saldo mas alto' -> 'factura con mayor saldo'; "
        "'cuantos clientes tienen cartera' -> 'cuantos clientes presentan cartera'; "
        "'pago mas grande' -> 'pago mas alto'; 'cuánto se consignó' -> 'cuánto se legalizó'; "
        "'qué entidad debe' -> 'saldo del cliente'.\n"
        "Conserva el nombre de cliente o número de factura. Devuelve solo la reformulación, "
        "sin etiquetas, explicación, cifras ni respuesta. Si no corresponde a esas intenciones, "
        "devuelve exactamente NO_RECONOCIDA.\n"
        f"Pregunta: {pregunta}"
    )
    body = json.dumps({"model": GEMMA_MODEL, "prompt": prompt, "stream": False}).encode()
    try:
        request = Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=60) as response:
            resultado = json.loads(response.read().decode("utf-8"))
        texto = str(resultado.get("response", "")).strip().strip('"`')
        if "\n" in texto:
            texto = texto.splitlines()[0].strip()
        if not texto or texto == "NO_RECONOCIDA" or len(texto) > 300:
            return None
        return texto
    except Exception:
        return None


def responder_con_contexto(pregunta, resultados):
    """Responde solo con fragmentos recuperados y cita el documento."""
    contexto = "\n\n".join(f"[{r['documento']} · {r['ubicacion']} · distancia {r['distancia']:.4f}]\n{r['texto']}"
                             for r in resultados)
    prompt = ("Responde en español usando exclusivamente el CONTEXTO. No inventes ni completes datos. "
              "Si el contexto no permite responder, devuelve NO_RESPUESTA. Cita al final el documento "
              "entre corchetes.\nPREGUNTA: " + pregunta + "\nCONTEXTO:\n" + contexto)
    body = json.dumps({"model": GEMMA_MODEL, "prompt": prompt, "stream": False}).encode()
    try:
        request = Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=60) as response:
            texto = str(json.loads(response.read().decode()).get("response", "")).strip()
        if not texto or texto == "NO_RESPUESTA" or len(texto) > 3000:
            return None
        return texto
    except Exception:
        return None
