# Ipsesita: asistente de cartera de Super_ips

enlace de video-presentación
https://drive.google.com/file/d/1nDSVM3n4mEM9HalpmP0hoGjPlgiS4Anb/view?usp=drive_link

Proceso basado en asistente de superfresco, se incluyen respuestas en gráficos con apoyo de ia.

IPssita es un asistente de consulta de cartera de una empresa dedica a la prestación de servicios de salud de tecnologías cubiertas por el plan de beneficios de salud y no cubiertos
se encuentra creada con el fin de dar respuesta en función de saldos por cliente, pagos realizados, facturas pagadas, saldos por departamento, etc es ideal para temas de conciliación de cartera con eps y gestión de cobro, se alimenta de 3 archivos tipo Excel: cartera por factura, pagos por factura, cartera por cliente. Un documento Word con reuniones de para la implementación de un software de dispensación de medicamentos con sus ajustes y solicitudes y un documento pdf de una notificación de cobro y suspensión de servicios a una entidad pagadora de salud, el agente genera graficos a través del chat en telegram, y respuestas en apoyo de la semántica gemma.


Ipsesita es un asistente en español para consultar cartera, facturas, pagos RBT, ajustes de facturación y comunicaciones de cobro. La información se toma únicamente de los archivos autorizados en `documentos`.

## Tema y documentos

| Documento | Uso |
|---|---|
| `CARTERA 2018 INFORME.xlsx` | Saldos consolidados por cliente. |
| `cartera_eps.xlsx` | Facturas, saldos, usuarios, vendedores y departamentos. |
| `FTRIN.xlsx` | Consignaciones asociadas a facturas. |
| `pagos RBT 23-10-2018.xlsx` | Pagos, valores legalizados y radicados. |
| `F-GD-02 V5 ACTA DE REUNION ....docx` | Requerimientos y ajustes del software de facturación y dispensación. |
| `2019-COMUNICACIÓN EXTERNA.pdf` | Comunicación de cartera, proyección de pagos y cierre de servicios. |

## Cómo funciona

```text
Pregunta en Telegram o consola
              |
              v
Normalización e identificación de intención
              |
       +------+------+
       |             |
       v             v
Consulta directa   Recuperación semántica
en Excel/Word/PDF  de fragmentos documentales
       |             |
       +------+------+
              v
Respuesta con fuente, hoja, página o fila
              |
              v
Registro anonimizado en PostgreSQL
```

El componente semántico local solo interpreta la pregunta y recupera fragmentos de los documentos. La respuesta se limita al contenido recuperado y a los cálculos realizados sobre las fuentes; no se completan datos ausentes.

## Instalación y ejecución

Desde la carpeta del proyecto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure `.env` con el token de Telegram, PostgreSQL y el modelo local. Después genere el índice semántico:

```powershell
python indexar.py
python telegram_bot.py
```

Para ejecutar pruebas:

```powershell
python -m unittest -v
```

## Índice semántico y distancia

`indexar.py` fragmenta los Excel, Word y PDF, calcula embeddings locales y guarda `.indice_semantico.json`. La configuración utilizada es:

```env
TAMANO_FRAGMENTO=1200
SOLAPAMIENTO=150
DISTANCIA_MAXIMA=0.55
FRAGMENTOS_MAXIMOS=4
```

Se eligió `DISTANCIA_MAXIMA=0.55` como límite inicial porque permite recuperar variaciones lingüísticas sin aceptar fragmentos demasiado alejados. Debe revisarse con la evaluación si se cambia el tamaño de fragmento, el número de fragmentos o el modelo.

Cuando se actualice un documento, vuelva a ejecutar `python indexar.py` antes de iniciar el bot.

## Funcionalidades

- Saldos por cliente, usuario, vendedor y departamento.
- Conteos y promedios de clientes, facturas y pagos.
- Cruce exacto de pagos RBT contra códigos de factura de cartera EPS.
- Identificación de pagos aplicados y pendientes por aplicar.
- Consultas sobre facturación, fórmula médica, copagos, cajas, unidades, portabilidad y LMA.
- Consultas sobre morosidad, cierre de servicios y proyección de pagos.
- Simulación de borradores de oficio para cualquier cliente con cartera.
- Gráficos de cartera por cliente, usuario, departamento y pagos por factura.
- Registro de conversaciones en PostgreSQL sin nombres ni usuarios de Telegram.

## Cruce RBT

El cruce compara `fac_nfap` de `pagos RBT 23-10-2018.xlsx`, hoja `2117-1438`, contra `codigo factura` de `cartera_eps.xlsx`, hoja `SAS (2)`.

| Estado | Registros | Valor legalizado |
|---|---:|---:|
| Coincidentes | 103 | $23.918.071 |
| Pendientes por aplicar | 1.461 | $433.943.312 |

## Evaluación

Las preguntas de prueba están en [evaluacion/preguntas_prueba.csv](./evaluacion/preguntas_prueba.csv). La medición se genera con `evaluacion/evaluar.py` y queda en [evaluacion/resultados.md](./evaluacion/resultados.md).

Resultado registrado:

| Medida | Resultado |
|---|---:|
| Documentos correctos | 14/15 |
| Respuestas correctas | 4 |
| Respuestas parciales | 10 |
| Respuestas incorrectas | 1 |
| Preguntas fuera de tema rechazadas | 3/3 |
| Tiempo promedio | 2,665 segundos |

Las respuestas parciales se determinan comparando el texto esperado y la fuente esperada; deben revisarse antes de la entrega final.

## Registro en PostgreSQL

Cada pregunta de texto recibida por Telegram se guarda en la tabla `interacciones` con fecha/hora, código anónimo, pregunta, respuesta, documento citado, distancia, estado y segundos. No se guardan nombres, usernames ni el ID de Telegram.

Consulta de verificación:

```sql
SELECT fecha_hora, codigo_anonimo, pregunta, respuesta,
       documento_citado, distancia, respondida, segundos
FROM interacciones
ORDER BY fecha_hora DESC;
```

## Limitaciones pendientes

- La evaluación actual tiene respuestas parciales que deben revisarse manualmente.
- El registro PostgreSQL requiere una base `super_ips` existente y credenciales válidas.
- El índice semántico debe regenerarse después de modificar documentos.
- Las preguntas de fuera de tema se rechazan mediante reglas; se debe ampliar la prueba si aparecen nuevos temas.
- Los gráficos se envían como imágenes, pero no existe todavía un tablero interactivo.
- Los borradores de oficio no se envían automáticamente y requieren revisión humana.
- Deben documentarse en la entrega los enlaces de la carpeta autorizada y del video, si aplica.

## Archivos principales

- `ipsesita.py`: consultas y reglas de respuesta.
- `telegram_bot.py`: conexión con Telegram.
- `indexar.py`: fragmentación, embeddings y recuperación semántica.
- `graficos.py`: generación de imágenes.
- `registro_interacciones.py`: registro anonimizado en PostgreSQL.
- `test_ipsesita.py`: pruebas automatizadas.
