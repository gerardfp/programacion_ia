"""Estado del proveedor ficticio. Cada operación de escritura usa una transacción."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

CONTACTOS = {"ana": "Ana Ferrer", "pau": "Pau Vidal"}
ESTADOS = ("Pendiente de recogida", "Recogido", "En reparto", "Entregado")


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def conexion(escritura=False):
    db = sqlite3.connect(os.environ.get("PROVEEDOR_DB", "proveedor.db"), timeout=5)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("BEGIN IMMEDIATE" if escritura else "BEGIN")
            yield db
    finally:
        db.close()


def iniciar():
    with conexion(True) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS cotizaciones (
          id INTEGER PRIMARY KEY, cp TEXT, kg INTEGER, centimos INTEGER,
          dias INTEGER, caduca TEXT);
        CREATE TABLE IF NOT EXISTS envios (
          id INTEGER PRIMARY KEY, cotizacion INTEGER UNIQUE, estado TEXT);
        CREATE TABLE IF NOT EXISTS historial (
          id INTEGER PRIMARY KEY, envio INTEGER, estado TEXT, fecha TEXT);
        CREATE TABLE IF NOT EXISTS mensajes (
          id INTEGER PRIMARY KEY, contacto TEXT, sentido TEXT, texto TEXT, fecha TEXT);
        CREATE TABLE IF NOT EXISTS operaciones (
          clave TEXT PRIMARY KEY, peticion TEXT, resultado TEXT);
        """)


def filas(db, sql, args=()):
    return [dict(f) for f in db.execute(sql, args)]


def contacto_valido(contacto):
    if contacto not in CONTACTOS:
        raise ValueError("Contacto desconocido. Usa ana o pau.")


def cotizar_envio(cp: str, kg: int) -> dict:
    """Cotiza un bulto de 1 a 3000 kg para un código postal de Castellón o Valencia."""
    if len(cp) != 5 or not cp.isascii() or not cp.isdigit() or not 1 <= kg <= 3000:
        raise ValueError("Comprueba el código postal y el peso (1–3000 kg).")
    if cp[:2] not in ("12", "46"):
        raise ValueError("Destino sin cobertura.")
    dias = 2 if cp.startswith("12") else 3
    coste = (1200 if dias == 2 else 1800) + 4 * kg
    vence = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat(timespec="seconds")
    with conexion(True) as db:
        cur = db.execute("INSERT INTO cotizaciones VALUES(NULL,?,?,?,?,?)", (cp, kg, coste, dias, vence))
        return filas(db, "SELECT * FROM cotizaciones WHERE id=?", (cur.lastrowid,))[0]


def una_vez(db, clave, datos, accion):
    if not 1 <= len(clave) <= 100:
        raise ValueError("Clave de operación inválida.")
    firma = json.dumps(datos, ensure_ascii=False)
    previa = db.execute("SELECT * FROM operaciones WHERE clave=?", (clave,)).fetchone()
    if previa:
        if previa["peticion"] != firma:
            raise ValueError("La clave ya identifica otra operación.")
        return json.loads(previa["resultado"])
    resultado = accion()
    db.execute("INSERT INTO operaciones VALUES(?,?,?)", (clave, firma, json.dumps(resultado)))
    return resultado


def agregar_mensaje(db, contacto, texto, sentido):
    contacto_valido(contacto)
    if not texto.strip() or len(texto) > 2000:
        raise ValueError("El mensaje debe contener entre 1 y 2000 caracteres.")
    cur = db.execute("INSERT INTO mensajes VALUES(NULL,?,?,?,?)", (contacto, sentido, texto, ahora()))
    return {"mensaje_id": cur.lastrowid, "contacto": contacto}


def enviar_mensaje(contacto: str, texto: str, clave: str) -> dict:
    """Entrega el texto aprobado al chat de ana o pau. La clave identifica el intento lógico."""
    with conexion(True) as db:
        return una_vez(db, clave, ["mensaje", contacto, texto],
                       lambda: agregar_mensaje(db, contacto, texto, "empresa"))


def responder(contacto: str, texto: str) -> dict:
    with conexion(True) as db:
        return agregar_mensaje(db, contacto, texto, "cliente")


def leer_conversacion(contacto: str) -> dict:
    """Lee el historial del chat del cliente ana o pau."""
    contacto_valido(contacto)
    with conexion() as db:
        return {"mensajes": filas(db, "SELECT * FROM mensajes WHERE contacto=? ORDER BY id", (contacto,))}


def reservar_envio(cotizacion: int, clave: str) -> dict:
    """Reserva un transporte usando una cotización vigente aprobada."""
    with conexion(True) as db:
        def reservar():
            c = db.execute("SELECT * FROM cotizaciones WHERE id=?", (cotizacion,)).fetchone()
            if not c or c["caduca"] <= ahora():
                raise ValueError("Cotización desconocida o caducada.")
            if db.execute("SELECT 1 FROM envios WHERE cotizacion=?", (cotizacion,)).fetchone():
                raise ValueError("La cotización ya tiene una reserva.")
            cur = db.execute("INSERT INTO envios VALUES(NULL,?,?)", (cotizacion, ESTADOS[0]))
            db.execute("INSERT INTO historial VALUES(NULL,?,?,?)", (cur.lastrowid, ESTADOS[0], ahora()))
            return {"envio_id": cur.lastrowid, "cotizacion": cotizacion}
        return una_vez(db, clave, ["reserva", cotizacion], reservar)


def seguimiento(envio: int) -> dict:
    """Consulta los estados registrados de un envío, por orden cronológico."""
    with conexion() as db:
        h = filas(db, "SELECT estado,fecha FROM historial WHERE envio=? ORDER BY id", (envio,))
        if not h:
            raise ValueError("Envío desconocido.")
        return {"envio_id": envio, "historial": h}


def avanzar(envio: int, esperado: str) -> dict:
    with conexion(True) as db:
        fila = db.execute("SELECT estado FROM envios WHERE id=?", (envio,)).fetchone()
        if not fila or fila[0] != esperado or esperado == ESTADOS[-1]:
            raise ValueError("El envío ya ha cambiado o ha finalizado.")
        estado = ESTADOS[ESTADOS.index(esperado) + 1]
        db.execute("UPDATE envios SET estado=? WHERE id=?", (estado, envio))
        db.execute("INSERT INTO historial VALUES(NULL,?,?,?)", (envio, estado, ahora()))
        return {"estado": estado}


def panel():
    with conexion() as db:
        return {"contactos": CONTACTOS, **{tabla: filas(db, f"SELECT * FROM {tabla} ORDER BY id")
                for tabla in ("cotizaciones", "envios", "historial", "mensajes")}}
