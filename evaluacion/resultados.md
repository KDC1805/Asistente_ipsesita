# Evaluación de Ipsesita

| Pregunta | Estado | Documento correcto | Segundos |
|---|---|---:|---:|
| ¿cuál es el saldo total de cartera 2018? | parcial | Sí | 0.103 |
| ¿cuál es el saldo del cliente ICA? | correcta | Sí | 0.001 |
| ¿cuál es el saldo del departamento Cauca? | correcta | Sí | 11.981 |
| ¿cuál es el saldo del usuario DCB? | parcial | Sí | 32.902 |
| ¿cuál es el saldo del vendedor 35 y usuario DCB? | parcial | Sí | 0.369 |
| ¿Quévendedor y usuario tiene la factura X--2 1830? | incorrecta | No | 0.022 |
| ¿cuánto se consignó para la factura 4616? | correcta | Sí | 0.132 |
| ¿cuánto se legalizó para la factura X--WX4685? | parcial | Sí | 1.404 |
| ¿Qué ajustes se solicitaron para la facturación de evento? | parcial | Sí | 0.196 |
| ¿Qué campos se aceptaron para la formula médica? | parcial | Sí | 0.000 |
| ¿cómo se corrige una formula médica? | parcial | Sí | 0.117 |
| ¿Qué solicitó el oficio de  cobro? | correcta | Sí | 0.343 |
| ¿Qué saldo quedaría si el cliente ICA paga el 20%? | parcial | Sí | 0.006 |
| ¿cómo sería un oficio de cobro para el cliente AME? | parcial | Sí | 0.129 |
| ¿Qué saldo quedaría si el usuario DCB recupera el 10%? | parcial | Sí | 0.271 |

## Resumen
- Documentos correctos: **14/15**.
- Respuestas correctas: **4**; parciales: **10**; incorrectas: **1**.
- Preguntas fuera de tema rechazadas: **3/3**.
- Tiempo promedio: **2.665 segundos**.
- Conclusión: mantener el código documental como fuente de verdad; revisar manualmente los casos parciales o incorrectos antes de entregar.

# Evaluación de Ipsesita

Ajuste cambiado entre mediciones: *FRAGMENTOS_MAXIMOS: 4 → 6*.
Se mantuvieron TAMANO_FRAGMENTO=1200, SOLAPAMIENTO=150, DISTANCIA_MAXIMA=0.55
y el mismo modelo. En cada configuración se hicieron dos ejecuciones: la primera
se descartó (carga inicial del modelo) y se registró la segunda.

| Medida | Medición 1 (4 fragmentos) | Medición 2 (6 fragmentos) |
|---|---|---|
| Documento correcto | 14/15 | 14/15 |
| Respuestas correctas | 4 | 4 |
| Respuestas parciales | 10 | 10 |
| Respuestas incorrectas | 1 | 1 |
| Fuera de tema rechazadas | 3/3 | 3/3 |
| Tiempo promedio | 0,793 s | 0,757 s |


## Conclusión
Nos quedamos con *6 fragmentos* (FRAGMENTOS_MAXIMOS=6). Con 6 no se perdió
calidad: el acierto del documento, las respuestas correctas, parciales e
incorrectas y el rechazo de preguntas fuera de tema fueron iguales que con 4, y
el tiempo promedio fue ligeramente menor (0,757 s frente a 0,793 s). Reconocemos
que esa diferencia de 0,036 s es pequeña y que esta prueba no mostró una mejora
en exactitud; elegimos 6 porque entrega más contexto documental al asistente en
las preguntas de redacción y requerimientos (oficios, ajustes de facturación) sin
costo medible en tiempo.


