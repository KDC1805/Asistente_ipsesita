--¿Que documentos se citan más?
select documento_citado,count(*) from interacciones group by documento_citado;

--¿Cuales preguntas quedaron sin respuesta?
select distinct (pregunta) from interacciones where respondida = 'false';

--¿Que porcentaje de preguntas quedaron sin respuesta cada día?
SELECT
    TO_CHAR(fecha_hora, 'YYYY/MM/DD') AS fecha,
    COUNT(*) AS total_preguntas,
    COUNT(*) FILTER (WHERE respondida = TRUE) AS respondidas,
    COUNT(*) FILTER (WHERE respondida = FALSE) AS no_respondidas,
    ROUND(
        COUNT(*) FILTER (WHERE respondida = FALSE) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS porcentaje_no_respondidas
FROM interacciones
GROUP BY TO_CHAR(fecha_hora, 'YYYY/MM/DD')
ORDER BY fecha;
