"""Backend de Eco Consumo: sirve paso2 y guarda usuarios en MySQL.

Uso:
    pip install -r requirements.txt
    (configurar .env con los datos de MySQL)
    python app.py
    abrir http://127.0.0.1:5000/paso2.html
"""
import os
import re
from datetime import date, datetime

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request, send_from_directory
from mysql.connector import errorcode
from werkzeug.security import generate_password_hash

load_dotenv()

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = AQUI
EXTENSIONES_PERMITIDAS = {".html", ".css"}

app = Flask(__name__)


def conectar():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", 3306)),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "eco_consumo"),
    )


def parsear_fecha(texto):
    """Convierte DD/MM/AA en una fecha. Devuelve None si no es válida."""
    try:
        fecha = datetime.strptime(texto, "%d/%m/%y").date()
        if fecha > date.today():
            fecha = fecha.replace(year=fecha.year - 100)
        return fecha
    except ValueError:
        return None


def error(mensaje, codigo=400):
    return jsonify(ok=False, error=mensaje), codigo


@app.post("/registro")
def registro():
    f = request.form
    nombre = f.get("nombre", "").strip()
    apellido = f.get("apellido", "").strip()
    nacimiento = f.get("nacimiento", "").strip()
    mail = f.get("mail", "").strip().lower()
    usuario = f.get("usuario", "").strip()
    clave = f.get("clave", "")
    direccion = f.get("direccion", "").strip()

    if not all([nombre, apellido, nacimiento, mail, usuario, clave, direccion]):
        return error("Completá todos los campos.")

    fecha = parsear_fecha(nacimiento)
    if fecha is None:
        return error("La fecha de nacimiento debe tener el formato DD/MM/AA.")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
        return error("El mail no es válido.")

    if not re.search(r"\d", clave) or not re.search(r"[A-Z]", clave):
        return error("La contraseña necesita al menos 1 número y 1 mayúscula.")

    con = None
    try:
        con = conectar()
        cur = con.cursor()
        cur.execute(
            "INSERT INTO usuarios "
            "(nombre, apellido, fecha_nacimiento, mail, usuario, clave_hash, direccion) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                nombre,
                apellido,
                fecha,
                mail,
                usuario,
                generate_password_hash(clave),
                direccion,
            ),
        )
        con.commit()
    except mysql.connector.Error as e:
        if e.errno == errorcode.ER_DUP_ENTRY:
            if "uq_usuarios_mail" in str(e.msg):
                return error("Ya existe una cuenta con ese mail.", 409)
            return error("Ese nombre de usuario ya está en uso.", 409)
        app.logger.exception("Error de MySQL en /registro")
        return error("No se pudo guardar la cuenta. Probá de nuevo.", 500)
    finally:
        if con is not None and con.is_connected():
            con.close()

    return jsonify(ok=True, redirigir="bienvenida.html")


@app.get("/")
def inicio():
    return send_from_directory(RAIZ, "paso2.html")


@app.get("/<path:nombre>")
def paginas(nombre):
    if os.path.dirname(nombre) or os.path.splitext(nombre)[1] not in EXTENSIONES_PERMITIDAS:
        abort(404)
    return send_from_directory(RAIZ, nombre)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)