"""Ipsesita: consultas locales con patrones en español y fuentes verificables."""
import re
import unicodedata
import os
from decimal import Decimal
from pathlib import Path
from functools import lru_cache
from openpyxl import load_workbook
from docx import Document
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

BASE = Path(__file__).resolve().parent / "documentos"
CONTACTO = (" Para ampliar la información, comuníquese con Katherine Delgado "
            "(ktdelgado@unico.co) o con  Edwar Gutiérrez (egutierrez@unico.co).")
NO = "No hay datos suficientes en los documentos para responder esa consulta." + CONTACTO
AYUDA = "No logré identificar la consulta. Puede escribirla de forma natural, sin signos de interrogación." + CONTACTO
PREGUNTAS = [
    "¿Cuál es el saldo total de cartera 2018?",
    "¿Cuál es el saldo del cliente ICA?",
    "¿Cuál es el saldo del departamento Cauca?",
    "¿Cuál es el saldo del usuario DCB?",
    "¿Cuál es el saldo del vendedor 35 y usuario DCB?",
    "¿Qué vendedor y usuario tiene la factura X--2 1830?",
    "¿Cuánto se consignó para la factura 4616?",
    "¿Cuánto se legalizó para la factura X--WX4685?",
    "¿Qué ajustes se solicitaron para la facturación de evento?",
    "¿Qué campos se aceptaron para la fórmula médica?",
    "¿Cómo se corrige una fórmula médica?",
    "¿Qué solicitó el oficio de cobro?",
    "¿Qué saldo quedaría si el cliente ICA paga el 20%?",
    "¿Cómo sería un oficio de cobro para el cliente AME?",
    "¿Qué saldo quedaría si el usuario DCB recupera el 10%?",
]


def normal(valor):
    s = unicodedata.normalize("NFD", str("" if valor is None else valor).lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).strip(" ¿?¡!.").split())


def dinero(n):
    return f"${n:,.2f}".translate(str.maketrans(",.", ".,"))


def archivo(patron):
    f, = BASE.glob(patron)
    return f


def filas(nombre, hoja):
    ruta = BASE / nombre
    return filas_cache(nombre, hoja, ruta.stat().st_mtime_ns)


@lru_cache(None)
def filas_cache(nombre, hoja, version):
    libro = load_workbook(BASE / nombre, read_only=True, data_only=True)
    try:
        return [(i, r) for i, r in enumerate(libro[hoja].values, 1) if i > 1 and any(r)]
    finally:
        libro.close()


def suma(datos, col):
    if not datos or any(not isinstance(r[col], (int, float)) for _, r in datos):
        raise ValueError
    return sum(Decimal(str(r[col])) for _, r in datos)


INFORME = "CARTERA 2018 INFORME.xlsx"
EPS = "cartera_eps.xlsx"
RBT = "pagos RBT 23-10-2018.xlsx"


def saldo(filtro):
    if filtro.startswith("cliente ") or filtro == "total de cartera 2018":
        clave = filtro.removeprefix("cliente ")
        datos = [(i,r) for i,r in filas(INFORME,"Hoja2")
                 if (normal(r[0]) == "total" if clave == filtro else
                     r[1] and clave in (normal(r[0]), normal(r[1])))]
        if len(datos) > 1:
            return "Hay varios clientes. Indique NIT/CC: " + ", ".join(str(r[0]) for _,r in datos)
        if not datos:
            return NO
        i,r = datos[0]
        return suma(datos,4), f"{INFORME}, Hoja2!E{i}", r[1]
    dep = filtro.startswith("departamento ")
    hoja = "SAS" if dep else "SAS (2)"
    datos = filas(EPS, hoja)
    for parte in filtro.split(" y "):
        tipo, clave = parte.split(" ",1)
        if tipo == "departamento":
            datos = [(i,r) for i,r in datos if normal(r[11]).endswith(" "+clave)
                     and clave in ("cauca","risaralda","caqueta")]
        else:
            col = {"usuario":14,"vendedor":13}[tipo]
            datos = [(i,r) for i,r in datos if normal(r[col]) == clave]
    if not datos:
        return NO
    nota = "; solo menciones explícitas al final de la descripción" if dep else ""
    return suma(datos,9 if dep else 10), f"{EPS}, {hoja}, {len(datos)} filas{nota}", filtro


def acta(inicio, fin=None):
    f = archivo("F-GD-02*.docx")
    for i,t in enumerate(Document(f).tables,1):
        for fila in t.rows:
            for celda in fila.cells:
                s = celda.text
                if inicio in s:
                    frag = s[s.index(inicio):]
                    if fin:
                        frag = frag[:frag.index(fin)+len(fin)]
                    else:
                        frag = frag.splitlines()[0]
                    return f"{frag.strip()} [{f.name}, tabla {i}]"
    return NO


def oficio():
    f = archivo("2019*.pdf")
    s = " ".join(PdfReader(f).pages[0].extract_text().split())
    inicio = s.index("se solicitó formalmente")
    return s[inicio:s.index(" , la cual",inicio)] + f". [{f.name}, p. 1]"


def consulta_oficio(tipo):
    f = archivo("2019*.pdf")
    fuente = f"[{f.name}, p. 1]"
    respuestas = {
        "morosidad": "La morosidad ascendía inicialmente a 53.129.121.214 y posteriormente representaba 80.442.486.904.",
        "entidad": "La entidad con morosidad es la Secretaría de Salud Departamental.",
        "cierre": "Después de no recibir una respuesta satisfactoria, el 28 de febrero de 2019 se notificó el cierre de servicios por el no pago.",
        "fecha": "El cierre fue anunciado el 28 de febrero de 2019 y estaba previsto a partir del 1 de marzo de 2019.",
        "afectados": "La comunicación se refiere a usuarios de EPS y a servicios de tecnologías NO PBS.",
        "notificada": "La comunicación indica que el cierre fue debidamente notificado en la Gobernación.",
        "medida": "Se solicitó formalmente una proyección y ejecución de pagos y, ante la falta de respuesta satisfactoria, se notificó el cierre de servicios.",
        "tecnologias": "Se mencionan servicios de tecnologías NO PBS (no incluidos en el plan de beneficios de salud).",
    }
    return respuestas[tipo] + " " + fuente


def simular_oficio_cliente(cliente):
    resultado = saldo("cliente " + normal(cliente))
    if isinstance(resultado, str):
        return resultado
    valor, fuente, nombre = resultado
    if valor <= 0:
        return f"El cliente {nombre} no presenta saldo positivo para simular el oficio [{fuente}]"
    return (f"Borrador de oficio persuasivo — no enviado\n\n"
            f"Señores {nombre}:\n\n"
            f"De acuerdo con la información de cartera, se registra un saldo pendiente de {dinero(valor)}. "
            "Solicitamos revisar y conciliar las obligaciones, remitir una proyección de pagos y confirmar su ejecución. "
            "En caso de que el pago ya se haya realizado, agradecemos enviar los soportes correspondientes.\n\n"
            "Este borrador replica el enfoque de la comunicación de cobro y debe ser revisado antes de enviarse. "
            f"[Datos: {fuente}; modelo: 2019-COMUNICACIÓN EXTERNA.pdf]")


def consulta_acta(tipo):
    respuestas = {
        "factura": ("Se solicitó que la facturación de evento utilizara el mismo modelo del comprobante de fórmula médica, "
                    "cargando una factura de venta en lugar de una nota de dispensación."),
        "campos": "Se aceptaron 3 diagnósticos, departamento, dosis y frecuencia, y portabilidad (SI/NO).",
        "diagnosticos": "El comprobante de fórmula, dispensación y factura de venta deben permitir incluir 3 diagnósticos; también se solicitó una plantilla para códigos diagnósticos.",
        "departamento": "Se solicitó un campo para departamento y otro para dosis y frecuencia, esta última alfanumérica.",
        "portabilidad": "En el comprobante de dispensación se debe seleccionar si presenta portabilidad (SI/NO).",
        "copagos": "Se estableció crear una caja por punto para controlar valores recaudados y obligaciones de consignación.",
        "lma": "Se solicitó claridad en la parametrización del contrato para automatizar la creación de facturas incluyendo LMA.",
        "factura_info": "La factura de venta debe permitir los campos requeridos para facturación de evento, incluidos 3 diagnósticos, departamento, dosis y frecuencia.",
        "pendientes": "Quedaron, entre otros, la consulta de usuarios activos como mejora futura, el ambiente de pruebas, pruebas de actividades, seguimiento semanal y entregas de plantillas y bases de datos.",
        "cajas": "Solo se manejarán dos tipos de medida: CAJAS y UNIDADES. La unidad de manejo es pastilla o tableta, aunque la codificación será por caja.",
        "presentacion": "Compras, traslados, sugeridos y consulta de inventarios deben manejar presentación en caja.",
        "generar": "Las ventas son la única opción de generar unidades.",
    }
    return respuestas[tipo] + " [F-GD-02 V5 ACTA DE REUNION ....docx]"


def pagos(clave, modo, persona=None):
    respuestas = []
    for nombre,hoja,idcol,col,etiqueta in [
        ("FTRIN.xlsx","Hoja1 (2)",9,4,"Consignado"),
        (RBT,"2117-1438",1,7,"Legalizado")]:
        if modo and modo != etiqueta:
            continue
        datos = [(i,r) for i,r in filas(nombre,hoja)
                 if r[2] is not None and normal(r[idcol]) == clave]
        if not datos:
            continue
        if persona:
            if nombre != RBT:
                continue
            matches = [r for _,r in filas(EPS,"SAS (2)")
                       if normal(r[3])+normal(r[4]) == clave]
            if len(matches)!=1 or not coincide(matches[0],persona):
                continue
        if nombre == RBT and not any(normal(r[1]) == normal(clave) for _, r in filas(EPS, "SAS (2)") if r[3]):
            respuestas.append(f"Pendiente por aplicar: {dinero(suma(datos,col))} legalizados en RBT "
                              f"(factura {clave} no cruza por código exacto) [{nombre}, {hoja}]")
            continue
        respuestas.append(f"{etiqueta}: {dinero(suma(datos,col))} [{nombre}, {hoja}, filas " +
                          ", ".join(str(i) for i,_ in datos) + "]")
    if respuestas:
        return "\n".join(respuestas)
    if any(nombre == RBT for nombre, *_ in [(RBT, "2117-1438", 1, 7, "Legalizado")]) and modo in (None, "Legalizado"):
        rbt_rows = [(i, r) for i, r in filas(RBT, "2117-1438") if r[1] and normal(r[1]) == normal(clave)]
        if rbt_rows:
            return (f"Pendiente por aplicar: {dinero(suma(rbt_rows, 7))} legalizados en RBT, "
                    f"pero la factura {clave} no cruza con cartera EPS por código exacto "
                    f"[{RBT}, hoja 2117-1438]")
    return ("No hay vínculo inequívoco entre pago y vendedor o usuario." + CONTACTO
            if persona else NO)


@lru_cache(None)
def cruce_rbt():
    """Cruce exacto RBT.fac_nfap contra cartera_eps.codigo factura."""
    cartera = {normal(r[3]) for _, r in filas(EPS, "SAS (2)") if r[3]}
    pagos_rbt = [(i, r) for i, r in filas(RBT, "2117-1438") if r[1]]
    aplicados = [(i, r) for i, r in pagos_rbt if normal(r[1]) in cartera]
    pendientes = [(i, r) for i, r in pagos_rbt if normal(r[1]) not in cartera]
    return aplicados, pendientes


def resumen_pendientes_rbt():
    aplicados, pendientes = cruce_rbt()
    va = sum(Decimal(str(r[7] or 0)) for _, r in aplicados)
    vp = sum(Decimal(str(r[7] or 0)) for _, r in pendientes)
    return (f"RBT: {len(aplicados)} pagos cruzan exactamente con cartera EPS por código de factura "
            f"({dinero(va)} legalizados); {len(pendientes)} no cruzan y quedan pendientes por aplicar "
            f"({dinero(vp)} legalizados). Cruce: {RBT}, hoja 2117-1438, campo fac_nfap "
            "contra cartera_eps.xlsx, hoja SAS (2), campo codigo factura.")


def facturas_pagadas_2018():
    aplicados, pendientes = cruce_rbt()
    total = len(aplicados) + len(pendientes)
    return (f"En el archivo RBT de 2018 hay {total} facturas con valor legalizado: "
            f"{len(aplicados)} cruzan con cartera EPS y {len(pendientes)} están pendientes por aplicar "
            f"[{RBT}, hoja 2117-1438, campo fac_nfap]")


def facturas_pendientes_rbt():
    _, pendientes = cruce_rbt()
    if not pendientes:
        return "No hay facturas RBT pendientes por aplicar."
    facturas = ", ".join(str(r[1]).strip() for _, r in pendientes)
    return (f"Facturas RBT pendientes por aplicar ({len(pendientes)}): {facturas} "
            f"[{RBT}, hoja 2117-1438, campo fac_nfap]")


def factura_mayor_saldo():
    datos = [(i, r) for i, r in filas(EPS, "SAS (2)" ) if isinstance(r[11], (int, float))]
    if not datos:
        return NO
    i, r = max(datos, key=lambda par: par[1][11])
    return (f"Factura con mayor saldo: {str(r[3]).strip()} — {dinero(r[11])}. "
            f"Vendedor: {str(r[13]).strip()}; usuario: {str(r[14]).strip()} "
            f"[{EPS}, SAS (2), fila {i}, campo SALDO]")


def departamento_mayor_saldo():
    totales = {}
    filas_dep = {}
    for i, r in filas(EPS, "SAS"):
        descripcion = normal(r[11])
        departamento = next((d for d in ("cauca", "risaralda", "caqueta", "putumayo", "huila")
                             if descripcion.endswith(" " + d)), None)
        if departamento and isinstance(r[9], (int, float)):
            totales[departamento] = totales.get(departamento, Decimal("0")) + Decimal(str(r[9]))
            filas_dep[departamento] = filas_dep.get(departamento, 0) + 1
    if not totales:
        return NO
    departamento = max(totales, key=totales.get)
    return (f"Departamento con mayor saldo: {departamento.title()} — {dinero(totales[departamento])} "
            f"({filas_dep[departamento]} registros) [{EPS}, SAS, campo COD/descripción y SALDO]")


def factura_mayor_pago():
    datos = [(i, r) for i, r in filas(RBT, "2117-1438")
             if r[1] and isinstance(r[7], (int, float))]
    if not datos:
        return NO
    i, r = max(datos, key=lambda par: par[1][7])
    cartera = {normal(x[3]) for _, x in filas(EPS, "SAS (2)") if x[3]}
    estado = "coincide con cartera EPS" if normal(r[1]) in cartera else "pendiente por aplicar (sin cruce)"
    return (f"Factura con mayor valor pagado: {str(r[1]).strip()} — {dinero(r[7])}; "
            f"estado: {estado} [{RBT}, hoja 2117-1438, fila {i}, campo Valor legalizado]")


def pago_mas_alto():
    datos = [(i, r) for i, r in filas(RBT, "2117-1438")
             if r[1] and isinstance(r[7], (int, float))]
    if not datos:
        return NO
    i, r = max(datos, key=lambda par: par[1][7])
    return (f"Pago más alto registrado: factura {str(r[1]).strip()}, "
            f"valor legalizado {dinero(r[7])}, radicado {str(r[8]).strip()} "
            f"[{RBT}, hoja 2117-1438, fila {i}]")


def radicado_pagado(clave=None):
    datos = [(i, r) for i, r in filas(RBT, "2117-1438")
             if r[1] and isinstance(r[7], (int, float)) and
             (clave is None or normal(r[1]) == normal(clave))]
    if not datos:
        return NO
    if clave is None:
        i, r = max(datos, key=lambda par: par[1][7])
    else:
        i, r = datos[0]
    return (f"Factura {str(r[1]).strip()}: radicado {str(r[8]).strip()}, "
            f"valor legalizado {dinero(r[7])} [{RBT}, hoja 2117-1438, fila {i}]")


def fecha_pago(clave):
    datos = [(i, r) for i, r in filas("FTRIN.xlsx", "Hoja1 (2)")
             if r[9] is not None and normal(r[9]) == normal(clave)]
    if not datos:
        return NO
    fechas = sorted({str(r[0]).split(" ")[0] for _, r in datos})
    return f"Fecha registrada de pago para {clave}: {', '.join(fechas)} [FTRIN.xlsx, Hoja1 (2)]"


def clientes_informe():
    return [(i, r) for i, r in filas(INFORME, "Hoja2")
            if r[0] and normal(r[0]) != "total" and r[1] and isinstance(r[4], (int, float))]


def conteo_clientes_cartera():
    datos = clientes_informe()
    if not datos:
        return NO
    return f"Clientes con cartera: {len(datos)} [{INFORME}, Hoja2, filas con NIT/CC y saldo]"


def promedio_cartera_clientes():
    datos = clientes_informe()
    if not datos:
        return NO
    promedio = sum(Decimal(str(r[4])) for _, r in datos) / Decimal(len(datos))
    return f"Promedio de saldo de cartera por cliente: {dinero(promedio)} ({len(datos)} clientes) [{INFORME}, Hoja2, columna SALDO DOCTO]"


def saldos_por_cliente():
    datos = clientes_informe()
    if not datos:
        return NO
    detalle = "\n".join(f"- {str(r[1]).strip()} ({r[0]}): {dinero(r[4])}" for _, r in datos)
    return f"Saldo de cartera por cliente [{INFORME}, Hoja2, columna SALDO DOCTO]:\n{detalle}"


def usuario_mas_facturas():
    grupos = {}
    for _, r in filas(EPS, "SAS (2)"):
        usuario = str(r[14] or "").strip()
        if usuario:
            grupos[usuario] = grupos.get(usuario, 0) + 1
    if not grupos:
        return NO
    usuario, cantidad = max(grupos.items(), key=lambda par: par[1])
    return f"Usuario con más facturas: {usuario} ({cantidad}) [{EPS}, SAS (2), campo USER]"


def usuario_mayor_saldo():
    grupos = {}
    for _, r in filas(EPS, "SAS (2)"):
        usuario = str(r[14] or "").strip()
        if usuario and isinstance(r[11], (int, float)):
            grupos[usuario] = grupos.get(usuario, Decimal("0")) + Decimal(str(r[11]))
    if not grupos:
        return NO
    usuario, saldo_total = max(grupos.items(), key=lambda par: par[1])
    return f"Usuario con mayor saldo acumulado: {usuario} — {dinero(saldo_total)} [{EPS}, SAS (2), campos USER y SALDO]"


def valor_pagado_2018():
    aplicados, pendientes = cruce_rbt()
    total = sum(Decimal(str(r[7] or 0)) for _, r in aplicados + pendientes)
    return f"Valor total legalizado en pagos RBT de 2018: {dinero(total)} [{RBT}, hoja 2117-1438, campo Valor legalizado]"


def promedio_facturas_pagadas():
    aplicados, pendientes = cruce_rbt()
    datos = aplicados + pendientes
    if not datos:
        return NO
    total = sum(Decimal(str(r[7] or 0)) for _, r in datos)
    return f"Promedio legalizado por factura pagada en 2018: {dinero(total / Decimal(len(datos)))} ({len(datos)} facturas) [{RBT}, campo Valor legalizado]"


def cliente_menor_saldo():
    datos = clientes_informe()
    if not datos:
        return NO
    i, r = min(datos, key=lambda par: par[1][4])
    return f"Cliente con menor saldo: {str(r[1]).strip()} ({r[0]}) — {dinero(r[4])} [{INFORME}, Hoja2!E{i}]"


def pendiente_mayor_pago():
    _, pendientes = cruce_rbt()
    if not pendientes:
        return NO
    i, r = max(pendientes, key=lambda par: r_value(par[1][7]))
    return (f"Factura no aplicada con mayor valor legalizado: {str(r[1]).strip()} — {dinero(r[7])}. "
            "La fuente RBT no trae saldo de cartera para esta factura; se muestra el valor legalizado como referencia, "
            f"no como saldo [{RBT}, fila {i}]")


def r_value(value):
    return Decimal(str(value or 0))


def coincide(r,persona):
    tipo,valor = persona.split()
    return normal(r[13 if tipo=="vendedor" else 14]) == valor


def consultar(q):
    if ("buenos dias" in q or "buenas tardes" in q or "buenas noches" in q or
            "buena noche" in q or "buen dia" in q):
        return "¡Buenas noches! Soy Ipsesita, tu agente de cartera. ¿En qué te puedo ayudar?"
    if ("sigues" in q and "ahi" in q) or ("estas" in q and "ahi" in q):
        return "¡Sí! Estoy aquí. ¿Qué necesitas?"
    if q in ("si", "sí", "ok", "bien", "entendido"):
        return "¡Sí! ¿Qué necesitas?"
    if any(palabra.startswith("hola") for palabra in q.split()):
        return "¡Hola! Soy Ipsesita, tu agente de cartera. ¿En qué te puedo ayudar?"
    if q == "preguntas":
        return "\n".join(f"{i}. {p}" for i,p in enumerate(PREGUNTAS,1))
    if q in [str(i) for i in range(1,16)]:
        q = normal(PREGUNTAS[int(q)-1])
    if q.startswith("pago de factura "):
        return pagos(q.removeprefix("pago de factura "), "Legalizado")
    if q.startswith("cuanto se legalizo para la factura "):
        return pagos(q.removeprefix("cuanto se legalizo para la factura "), "Legalizado")
    palabras = set(q.split())
    terminos_pago = {"pago", "pagos", "pagaron", "pagadas", "pagada", "realizaron", "realizados"}
    hay_pago = bool(palabras & terminos_pago)
    hay_factura = any(palabra.startswith("factur") for palabra in palabras)
    if "2018" in palabras and hay_pago and ("valor" in palabras or "importe" in palabras):
        return valor_pagado_2018()
    if ("2018" in palabras and hay_pago and
            (hay_factura or palabras & {"cuantos", "cuantas", "cantidad", "numero"})):
        return facturas_pagadas_2018()
    if "oficio" in palabras:
        if "modelo" in palabras or "replicar" in palabras or "replica" in palabras or "simular" in palabras:
            coincidencia = re.search(r"cliente ([\w-]+)", q)
            if not coincidencia:
                coincidencia = re.search(r"para ([\w-]+)", q)
            return simular_oficio_cliente(coincidencia.group(1)) if coincidencia else (
                "Indique el cliente, por ejemplo: simular oficio para el cliente AME.")
        if "morosidad" in palabras or ("valor" in palabras and "cartera" in palabras):
            return consulta_oficio("morosidad")
        if "entidad" in palabras or "quien" in palabras:
            return consulta_oficio("entidad")
        if "despues" in palabras or "ocurrio" in palabras or "respuesta" in palabras:
            return consulta_oficio("cierre")
        if "cuando" in palabras or "fecha" in palabras:
            return consulta_oficio("fecha")
        if "usuarios" in palabras or "afectaba" in palabras:
            return consulta_oficio("afectados")
        if "notificada" in palabras or "notifico" in palabras:
            return consulta_oficio("notificada")
        if "medida" in palabras or "persuasiva" in palabras:
            return consulta_oficio("medida")
        if "tecnologias" in palabras or "servicios" in palabras:
            return consulta_oficio("tecnologias")
    if ("morosidad" in palabras and ("valor" in palabras or "cartera" in palabras)) or \
            ("valor" in palabras and "actualizado" in palabras and "cartera" in palabras):
        return consulta_oficio("morosidad")
    if "entidad" in palabras and ("morosidad" in palabras or "notificada" in palabras):
        return consulta_oficio("entidad" if "morosidad" in palabras else "notificada")
    if "cierre" in palabras and ("servicios" in palabras or "cuando" in palabras or "fecha" in palabras):
        return consulta_oficio("fecha")
    if "ocurrio" in palabras and "respuesta" in palabras:
        return consulta_oficio("cierre")
    if "usuarios" in palabras and "servicios" in palabras:
        return consulta_oficio("afectados")
    if "medida" in palabras and ("incumplimiento" in palabras or "persuasiva" in palabras):
        return consulta_oficio("medida")
    if "copagos" in palabras or ("manejo" in palabras and "copago" in palabras):
        return consulta_acta("copagos")
    if "automatizar" in palabras and ("facturacion" in palabras or "facturas" in palabras):
        return consulta_acta("lma")
    if (("cajas" in palabras or "caja" in palabras) and
            ("unidades" in palabras or "manejo" in palabras or "definio" in palabras or
             len(palabras) == 1)):
        return consulta_acta("cajas")
    if "unidades" in palabras and any(x in palabras for x in ("generar", "gentar", "ventas")):
        return consulta_acta("generar")
    if "presentacion" in palabras and "caja" in palabras:
        return consulta_acta("presentacion")
    if "portabilidad" in palabras:
        return consulta_acta("portabilidad")
    if "diagnosticos" in palabras or "diagnostico" in palabras:
        return consulta_acta("diagnosticos")
    if "departamento" in palabras and ("dosis" in palabras or "frecuencia" in palabras):
        return consulta_acta("departamento")
    if "campos" in palabras and ("comprobante" in palabras or "formula" in palabras):
        return consulta_acta("campos")
    if "factura" in palabras and "informacion" in palabras:
        return consulta_acta("factura_info")
    if ("mejoras" in palabras or "pendientes" in palabras) and "sistema" in palabras:
        return consulta_acta("pendientes")
    if ("formula" in palabras or "fórmula" in palabras) and any(x in palabras for x in ("corrige", "corregir", "error", "digitacion", "incorrectamente")):
        return acta("Se establece que para los errores en la digitación")
    if "comprobante" in palabras and "dispensacion" in palabras and ("procedimiento" in palabras or "genero" in palabras or "generado" in palabras):
        return acta("Se establece que para los errores en la digitación")
    if "facturacion" in palabras and "evento" in palabras:
        return acta("Se solicita por parte del equipo de facturación")
    if "borrador" in palabras and "oficio" in palabras and "cliente" in palabras:
        coincidencia = re.search(r"cliente (\w+)", q)
        if coincidencia:
            return consultar(f"como seria un oficio de cobro para el cliente {coincidencia.group(1)}")
        return NO
    if (("facturas" in palabras or "factura" in palabras) and
            any(x in palabras for x in ("pagaron", "pagadas", "pagada", "pagos", "pago")) and
            "2018" in palabras):
        return facturas_pagadas_2018()
    if (("pendientes" in palabras or "pendiente" in palabras or "aplicar" in palabras) and
            ("facturas" in palabras or "factura" in palabras) and
            ("cuales" in palabras or "cuáles" in palabras or "lista" in palabras or "listar" in palabras)):
        return facturas_pendientes_rbt()
    if (("cuantos" in palabras or "cuantas" in palabras or "cantidad" in palabras or
         "numero" in palabras) and any(p.startswith("cliente") for p in palabras) and
            "cartera" in palabras):
        return conteo_clientes_cartera()
    if "usuario" in palabras and any(x in palabras for x in ("mas", "mayor", "maximo")):
        if "facturas" in palabras or "factura" in palabras:
            return usuario_mas_facturas()
        if "saldo" in palabras or "cartera" in palabras:
            return usuario_mayor_saldo()
    if ("valor" in palabras and ("pagaron" in palabras or "pagado" in palabras or "pago" in palabras)
            and "2018" in palabras):
        return valor_pagado_2018()
    if ("promedio" in palabras or "media" in palabras) and ("facturas" in palabras or "pagadas" in palabras):
        return promedio_facturas_pagadas()
    if "cliente" in palabras and any(x in palabras for x in ("menor", "minimo", "minima", "bajo")) and "saldo" in palabras:
        return cliente_menor_saldo()
    if (("factura" in palabras or "facturas" in palabras) and
            ("aplicada" in palabras or "aplicadas" in palabras or "aplicar" in palabras) and
            any(x in palabras for x in ("mayor", "maximo", "saldo", "valor"))):
        return pendiente_mayor_pago()
    if ("promedio" in palabras or "media" in palabras) and "cartera" in palabras:
        return promedio_cartera_clientes()
    if "cliente" in palabras and "cada" in palabras and "saldo" in palabras:
        return saldos_por_cliente()
    if "oficio" in palabras and ("solicito" in palabras or "solicito" in palabras or "pidio" in palabras):
        return oficio()
    if "cajas" in palabras and "unidades" in palabras:
        return acta("Sólo se manejarán dos tipos de medida")
    if "unidades" in palabras and any(x in palabras for x in ("generar", "gentar", "ventas")):
        return acta("Las ventas es la única opción de generar unidades")
    if ("pago" in palabras or "pagado" in palabras or "pagos" in palabras) and \
            any(x in palabras for x in ("mayor", "alto", "alta", "mas", "maximo")):
        return pago_mas_alto()
    if "radicado" in palabras and ("pagado" in palabras or "pago" in palabras or "factura" in palabras):
        coincidencia = re.search(r"factura ([\w-]+)", q)
        return radicado_pagado(coincidencia.group(1) if coincidencia else None)
    if "fecha" in palabras and "pago" in palabras:
        coincidencia = re.search(r"factura ([\w-]+)", q)
        if coincidencia:
            return fecha_pago(coincidencia.group(1))
        return NO
    if ("factura" in palabras and "saldo" in palabras and
            any(x in palabras for x in ("mayor", "maximo", "alta", "alto", "mas"))):
        return factura_mayor_saldo()
    if ("departamento" in palabras and ("saldo" in palabras or "cartera" in palabras) and
            any(x in palabras for x in ("mayor", "maximo", "alta", "alto", "mas"))):
        return departamento_mayor_saldo()
    if ("factura" in palabras and ("pagado" in palabras or "pago" in palabras or
                                   "legalizado" in palabras) and
            any(x in palabras for x in ("mayor", "maximo", "alta", "alto", "mas"))):
        return factura_mayor_pago()
    if "rbt" in palabras and ("pendientes" in palabras or "pendiente" in palabras or
                              "cruzan" in palabras or "cruzar" in palabras or "cruzado" in palabras or
                              "cruce" in palabras):
        return resumen_pendientes_rbt()
    if ("saldo" in palabras or "adeuda" in palabras or "debe" in palabras) and "quedaria" not in palabras:
        for tipo in ("cliente", "departamento", "usuario", "vendedor"):
            if tipo in palabras:
                pos = q.split().index(tipo)
                partes = q.split()
                if pos + 1 < len(partes):
                    clave = partes[pos + 1]
                    if tipo in ("usuario", "vendedor") and pos + 3 < len(partes) and partes[pos + 2] == "y":
                        otro = partes[pos + 3]
                        tipo_otro = "usuario" if tipo == "vendedor" else "vendedor"
                        resultado = saldo(f"{tipo} {clave} y {tipo_otro} {otro}")
                    else:
                        resultado = saldo(f"{tipo} {clave}")
                    if not isinstance(resultado, str):
                        return f"{dinero(resultado[0])} [{resultado[1]}]"
                    return resultado
    m = re.fullmatch(r"(?:cual es el |cuanto es el |que )?saldo(?: tiene| de| del)?(?: el)? (total de cartera 2018|cliente \w+|departamento \w+|(?:usuario|vendedor) \w+(?: y (?:usuario|vendedor) \w+)?)",q)
    hip = re.fullmatch(r"que saldo quedaria si el (cliente \w+|usuario \w+|vendedor \w+) (?:paga|recupera) el (\d{1,3})\s*%",q)
    carta = re.fullmatch(r"(?:como seria un |genera un |redacta un )oficio de cobro para el cliente (\w+)",q)
    if m or hip or carta:
        resultado = saldo("cliente "+carta[1] if carta else (hip or m)[1])
        if isinstance(resultado,str):
            return resultado
        n,fuente,nombre = resultado
        if hip:
            if int(hip[2])>100 or n<0:
                return NO
            return f"Supuesto, no pago registrado: {dinero(n*(100-int(hip[2]))/100)} [{fuente}]"
        if carta:
            if n<=0:
                return NO
            return (f"Borrador persuasivo, no enviado. Señores {nombre}: el informe de 2018 registra "
                    f"un saldo de {dinero(n)}. Solicitamos conciliarlo y, si continúa pendiente, "
                    "remitir la proyección de pagos y confirmar su ejecución. Si ya pagaron, "
                    f"agradecemos enviar los soportes. Super_ips. [{fuente}; modelo: {oficio().split('[')[1]}")
        return f"{dinero(n)} [{fuente}]"
    m = re.fullmatch(r"(?:que vendedor y usuario tiene la factura|vendedor y usuario de la factura|saldo de la factura) ([\w-]+)(?: (\d+))?",q)
    if m:
        codigo = normal(m[1]) + (normal(m[2]) if m[2] else "")
        datos = [(i,r) for i,r in filas(EPS,"SAS (2)") if
                 normal(r[3]) == codigo or (not m[2] and normal(r[3]) == normal(m[1]))]
        if len(datos)!=1:
            return NO if not datos else "Factura ambigua. Indique prefijo y número; si persiste, no es única."
        i,r = datos[0]
        valor = dinero(suma(datos,11)) if q.startswith("saldo") else f"Vendedor: {str(r[13]).strip()}; usuario: {str(r[14]).strip()}"
        return f"{valor} [{EPS}, SAS (2), fila {i}]"
    m = re.fullmatch(r"(cuanto se consigno|cuanto se legalizo|cuanto se pago|pago|pagos)(?: para| de)? ?(?:la )?factura ([\w-]+)(?: del (usuario \w+|vendedor \w+))?",q)
    if m:
        return pagos(m[2],{"cuanto se consigno":"Consignado","cuanto se legalizo":"Legalizado"}.get(m[1]),m[3])
    if re.fullmatch(r"pagos del (?:usuario|vendedor) \w+",q):
        return ("Los pagos no identifican vendedor ni usuario. No puedo atribuirles un importe "
                "sin un cruce inequívoco." + CONTACTO)
    if q in (normal(PREGUNTAS[8]),"ajustes de facturacion de evento"):
        return acta("Se solicita por parte del equipo de facturación")
    if q in (normal(PREGUNTAS[9]),"campos de la formula medica"):
        return acta("A acepta incluir","Portabilidad (SI/NO)")
    if q == normal(PREGUNTAS[10]):
        return acta("Se establece que para los errores")
    if q == normal(PREGUNTAS[11]):
        return oficio()
    if q in ("que pagos rbt estan pendientes por aplicar", "pendientes por aplicar rbt",
             "cuales pagos rbt no cruzan"):
        return resumen_pendientes_rbt()
    if q == "que se propuso para los copagos":
        return acta("Para el manejo de copagos")
    if q == "que se solicito para automatizar la facturacion":
        return acta("Claridad en la parametrización")
    return AYUDA


def responder(pregunta):
    try:
        original = normal(pregunta)
        respuesta = consultar(original)
        if respuesta == AYUDA and os.getenv("GEMMA_ENABLED", "false").lower() == "true":
            from indexar import buscar
            from gemma_client import responder_con_contexto
            recuperados = buscar(pregunta)
            if recuperados:
                contextual = responder_con_contexto(pregunta, recuperados)
                if contextual:
                    return contextual
            from gemma_client import interpretar_pregunta
            reformulada = interpretar_pregunta(pregunta)
            if reformulada:
                alternativa = consultar(normal(reformulada))
                if alternativa not in (AYUDA, NO):
                    return alternativa
        return respuesta
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return NO


if __name__ == "__main__":
    print("Ipsesita | Super_ips · Consultas en español · Escriba salir para terminar.")
    print("1–12: documentos. 13–15: supuestos. Escriba el número o cambie los datos de una pregunta.")
    print(responder("preguntas"))
    while True:
        try:
            entrada = input("\nUsted: ")
        except (EOFError, KeyboardInterrupt):
            break
        if normal(entrada) == "salir":
            break
        print("Ipsesita:", responder(entrada))

