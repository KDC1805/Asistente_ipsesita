"""Registro anonimizado de consultas en PostgreSQL."""
import hashlib
import logging
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
SALT_FILE = BASE / ".auditoria_salt"
DDL = """
CREATE TABLE IF NOT EXISTS interacciones (
    id BIGSERIAL PRIMARY KEY,
    fecha_hora TIMESTAMPTZ NOT NULL,
    codigo_anonimo VARCHAR(16) NOT NULL,
    pregunta TEXT NOT NULL,
    respuesta TEXT NOT NULL,
    documento_citado TEXT,
    distancia DOUBLE PRECISION,
    respondida BOOLEAN NOT NULL,
    segundos NUMERIC(12,4) NOT NULL
)
"""

def _salt():
    valor = os.getenv("AUDIT_SALT")
    if valor:
        return valor
    if not SALT_FILE.exists():
        SALT_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
    return SALT_FILE.read_text(encoding="utf-8").strip()

def codigo_anonimo(telegram_id):
    return hashlib.sha256(f"{_salt()}:{telegram_id}".encode("utf-8")).hexdigest()[:16]

def documento_de(respuesta):
    coincidencia = re.search(r"\[([^\]]+)\]", respuesta or "")
    return coincidencia.group(1) if coincidencia else None

def respondida(respuesta):
    texto = (respuesta or "").lower()
    return not (texto.startswith("no hay datos") or texto.startswith("no logré") or
                texto.startswith("no logre") or texto.startswith("no reconocí") or
                texto.startswith("no reconoci"))

def _conexion():
    import psycopg
    url = os.getenv("DATABASE_URL")
    if url:
        return psycopg.connect(url)
    return psycopg.connect(host=os.getenv("PGHOST", "localhost"),
                           port=os.getenv("PGPORT", "5432"),
                           dbname=os.getenv("PGDATABASE", "super_ips"),
                           user=os.getenv("PGUSER", "postgres"),
                           password=os.getenv("PGPASSWORD", ""))

def guardar(telegram_id, pregunta, respuesta, segundos, distancia=None):
    try:
        with _conexion() as conexion:
            conexion.execute(DDL)
            conexion.execute("""INSERT INTO interacciones
                (fecha_hora, codigo_anonimo, pregunta, respuesta, documento_citado,
                 distancia, respondida, segundos)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (datetime.now(timezone.utc), codigo_anonimo(telegram_id), pregunta,
                 respuesta, documento_de(respuesta), distancia, respondida(respuesta),
                 round(segundos, 4)))
    except Exception:
        logging.exception("No fue posible registrar la interacción en PostgreSQL")
