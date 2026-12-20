"""Generación de gráficos de cartera a partir de los archivos de Super_ips."""
from pathlib import Path
import matplotlib.pyplot as plt
from openpyxl import load_workbook

BASE = Path(__file__).resolve().parent / "documentos"
SALIDA = Path(__file__).resolve().parent / "graficos_generados"


def _guardar(figura, nombre):
    SALIDA.mkdir(exist_ok=True)
    ruta = SALIDA / nombre
    figura.tight_layout()
    figura.savefig(ruta, dpi=150, format="png")
    plt.close(figura)
    return ruta


def _millones(valor):
    return f"${valor / 1_000_000:,.1f} M".replace(",", "X").replace(".", ",").replace("X", ".")


def _etiquetar_barras(eje, barras, valores, horizontal=False):
    for barra, valor in zip(barras, valores):
        etiqueta = _millones(valor)
        if horizontal:
            eje.text(barra.get_width(), barra.get_y() + barra.get_height() / 2,
                     " " + etiqueta, va="center", fontsize=8)
        else:
            eje.text(barra.get_x() + barra.get_width() / 2, barra.get_height(),
                     etiqueta, ha="center", va="bottom", fontsize=8, rotation=45)


def cartera_por_cliente():
    libro = load_workbook(BASE / "CARTERA 2018 INFORME.xlsx", read_only=True, data_only=True)
    filas = [r for r in libro["Hoja2"].iter_rows(min_row=2, values_only=True)
             if r[0] and str(r[0]).lower() != "total" and r[1] and isinstance(r[4], (int, float))]
    filas.sort(key=lambda r: r[4], reverse=True)
    nombres = [str(r[1]).strip() for r in filas[:15]][::-1]
    valores = [r[4] for r in filas[:15]][::-1]
    figura, eje = plt.subplots(figsize=(10, 7))
    barras = eje.barh(nombres, valores, color="#4169E1")
    _etiquetar_barras(eje, barras, valores, horizontal=True)
    eje.set_title("Top 15 clientes por saldo de cartera")
    eje.set_xlabel("Saldo (millones de pesos en las etiquetas)")
    return _guardar(figura, "cartera_por_cliente.png")


def cartera_por_usuario():
    libro = load_workbook(BASE / "cartera_eps.xlsx", read_only=True, data_only=True)
    grupos = {}
    for r in libro["SAS (2)"].iter_rows(min_row=2, values_only=True):
        usuario = str(r[14] or "").strip()
        if usuario and isinstance(r[11], (int, float)):
            grupos[usuario] = grupos.get(usuario, 0) + r[11]
    datos = sorted(grupos.items(), key=lambda x: x[1], reverse=True)[:15][::-1]
    figura, eje = plt.subplots(figsize=(10, 7))
    valores = [x[1] for x in datos]
    barras = eje.barh([x[0] for x in datos], valores, color="#4169E1")
    _etiquetar_barras(eje, barras, valores, horizontal=True)
    eje.set_title("Top 15 usuarios por saldo de cartera")
    eje.set_xlabel("Saldo (millones de pesos en las etiquetas)")
    return _guardar(figura, "cartera_por_usuario.png")


def cartera_por_departamento():
    libro = load_workbook(BASE / "cartera_eps.xlsx", read_only=True, data_only=True)
    grupos = {}
    for r in libro["SAS"].iter_rows(min_row=2, values_only=True):
        descripcion = str(r[11] or "").strip()
        departamento = next((d for d in ("Cauca", "Risaralda", "Caquetá", "Putumayo", "Huila")
                             if descripcion.lower().endswith(d.lower())), None)
        if departamento and isinstance(r[9], (int, float)):
            grupos[departamento] = grupos.get(departamento, 0) + r[9]
    datos = sorted(grupos.items(), key=lambda x: x[1], reverse=True)
    figura, eje = plt.subplots(figsize=(10, 6))
    valores = [x[1] for x in datos]
    barras = eje.bar([x[0] for x in datos], valores, color="#4169E1")
    _etiquetar_barras(eje, barras, valores)
    eje.set_title("Cartera por departamento")
    eje.set_ylabel("Saldo (millones de pesos en las etiquetas)")
    return _guardar(figura, "cartera_por_departamento.png")


def pagos_rbt():
    libro = load_workbook(BASE / "pagos RBT 23-10-2018.xlsx", read_only=True, data_only=True)
    filas = [(str(r[1]).strip(), r[7]) for r in libro["2117-1438"].iter_rows(min_row=2, values_only=True)
             if r[1] and isinstance(r[7], (int, float))]
    filas.sort(key=lambda x: x[1], reverse=True)
    datos = filas[:15][::-1]
    figura, eje = plt.subplots(figsize=(10, 7))
    valores = [x[1] for x in datos]
    barras = eje.barh([x[0] for x in datos], valores, color="#4169E1")
    _etiquetar_barras(eje, barras, valores, horizontal=True)
    eje.set_title("Top 15 facturas por valor legalizado RBT")
    eje.set_xlabel("Valor legalizado (millones de pesos en las etiquetas)")
    return _guardar(figura, "pagos_rbt.png")


def generar_grafico(pregunta):
    texto = pregunta.lower()
    if "departamento" in texto:
        return cartera_por_departamento()
    if "usuario" in texto:
        return cartera_por_usuario()
    if "pago" in texto or "factura" in texto or "radicado" in texto:
        return pagos_rbt()
    return cartera_por_cliente()
