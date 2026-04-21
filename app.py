import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_file
from fpdf import FPDF
import io
import stripe
import qrcode
from flask import send_file
dotenv_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path, override=True)

# Importamos todas las funciones de tu archivo procedures.py
import db
from procedures import (
    crear_usuario, login_user, logout, actualizar_perfil, obtener_usuario,
    gestionar_usuarios, crear_evento, editar_evento,
    eliminar_evento, obtener_detalles_evento, obtener_eventos_disponibles,
    comprar_boleto, obtener_ordenes_usuario,
    generar_reporte_ventas, enviar_notificacion, supervisar_eventos,
    administrar_boletos, consultar_ventas, validar_qr, obtener_info_qr, obtener_info_orden, generar_reporte_pagos, exportar_pdf,
    generar_reporte_asistencia, actualizar_estado,
    generar_boletos, marcar_usado, generar_reportes, obtener_asientos_disponibles, ejecutar_validar_qr_sp
)

app = Flask(__name__)

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
if not stripe.api_key:
    print("[Stripe] STRIPE_SECRET_KEY no cargada. Revisa tu .env")
elif stripe.api_key.startswith("pk_"):
    print("[Stripe] ERROR: STRIPE_SECRET_KEY parece ser una clave pública pk_. Cambia por sk_.")
else:
    print(f"[Stripe] Clave secreta cargada: {stripe.api_key[:4]}...{stripe.api_key[-4:]}")

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/", defaults={"path": ""}, methods=["OPTIONS"])
@app.route("/<path:path>", methods=["OPTIONS"])
def handle_options(path):
    return ("", 204)


# --- RUTAS DE USUARIOS ---

@app.route("/api/crear-usuario", methods=["POST"])
def api_crear_usuario():
    data = request.json
    
    # Extraemos los parámetros del JSON
    nombre = data.get("nombre")
    email = data.get("email")
    password = data.get("password")
    tipo = data.get("tipo", "cliente")

    result = crear_usuario(nombre, email, password, tipo)

    if result["success"]:
        return jsonify(result), 201
    else:
        return jsonify(result), 500


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.json
    
    result = login_user(data.get("email"), data.get("password"))

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 401


@app.route("/api/logout", methods=["POST"])
def api_logout():
    data = request.json
    
    result = logout(data.get("user_id"))

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 400
@app.route("/api/actualizar-perfil", methods=["POST"])
def api_actualizar_perfil():
    data = request.json
    
    result = actualizar_perfil(
        data.get("user_id"),
        data.get("nombre"),
        data.get("email"),
        data.get("password")
    )

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 400

@app.route("/api/usuarios", methods=["GET"])
def api_gestionar_usuarios():
    # Como es un GET para listar, no lleva cuerpo JSON
    result = gestionar_usuarios()

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 500

@app.route("/api/mi-perfil/<int:user_id>", methods=["GET"])
def api_obtener_perfil(user_id):
    result = obtener_usuario(user_id)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 404


# --- RUTAS DE EVENTOS ---

@app.route("/api/crear-evento", methods=["POST"])
def api_crear_evento():
    data = request.json
    
    result = crear_evento(
        data.get("titulo"),
        data.get("fecha"),
        data.get("ubicacion"),
        data.get("capacidad"),
        data.get("descripcion"),
        data.get("categoria", "") or "",
        data.get("org_id")
    )

    if result["success"]:
        return jsonify(result), 201
    else:
        return jsonify(result), 400
@app.route("/api/editar-evento", methods=["POST"])
def api_editar_evento():
    data = request.json
    
    result = editar_evento(
        data.get("evento_id"),
        data.get("titulo"),
        data.get("fecha"),
        data.get("ubicacion"),
        data.get("capacidad"),
        data.get("descripcion"),
        data.get("categoria", "") or "",
    )

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 400

@app.route("/api/eliminar-evento", methods=["POST"])
def api_eliminar_evento():
    data = request.json
    
    result = eliminar_evento(data.get("evento_id"))

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 400

@app.route("/api/evento/<int:evento_id>", methods=["GET"])
def api_obtener_detalles_evento(evento_id):
    # El ID del evento viene directamente en la URL /api/evento/5
    result = obtener_detalles_evento(evento_id)

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 404


# --- RUTAS DE REPORTES Y NOTIFICACIONES ---

@app.route("/api/enviar-notificacion", methods=["POST"])
def api_enviar_notificacion():
    data = request.json
    
    result = enviar_notificacion(
        data.get("usuario_id"),
        data.get("mensaje")
    )

    if result["success"]:
        return jsonify(result), 200
    else:
        return jsonify(result), 400

@app.route("/api/supervisar-eventos", methods=["POST"])
def api_supervisar_eventos():
    result = supervisar_eventos()
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/eventos-disponibles", methods=["GET"])
def api_eventos_disponibles():
    result = obtener_eventos_disponibles()
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 500

@app.route("/api/asientos-disponibles/<int:evento_id>", methods=["GET"])
def api_asientos_disponibles(evento_id):
    result = obtener_asientos_disponibles(evento_id)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 500

@app.route("/api/comprar-boleto", methods=["POST"])
def api_comprar_boleto():
    data = request.json
    result = comprar_boleto(
        data.get("usuario_id"),
        data.get("evento_id"),
        data.get("cantidad", 1),
        data.get("metodo", "Stripe"),
        data.get("boleto_id"),
        data.get("seat_label")
    )
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/create-payment-intent", methods=["POST"])
def api_create_payment_intent():
    data = request.json or {}
    print("[Stripe] create-payment-intent payload:", data)
    evento_id = data.get("evento_id")
    boleto_id = data.get("boleto_id")
    cantidad = int(data.get("cantidad", 1))
    if not evento_id and not boleto_id:
        return jsonify({"success": False, "error": "Evento o boleto no especificado."}), 400

    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if boleto_id is not None:
            cursor.execute(
                "SELECT precio, evento_id FROM Boletos WHERE id = %s AND estado = 'Disponible'",
                (boleto_id,)
            )
            boletos = cursor.fetchall()
            if not boletos:
                return jsonify({"success": False, "error": "El asiento seleccionado no está disponible."}), 400
        else:
            cursor.execute(
                "SELECT precio FROM Boletos WHERE evento_id = %s AND estado = 'Disponible' LIMIT %s",
                (evento_id, cantidad)
            )
            boletos = cursor.fetchall()
            if not boletos or len(boletos) < cantidad:
                return jsonify({"success": False, "error": "No hay suficientes boletos disponibles."}), 400

        total = sum(float(boleto["precio"] or 0) for boleto in boletos)
        amount = int(round(total * 100))

        if amount <= 0:
            return jsonify({"success": False, "error": "El monto del pago no es válido."}), 400

        stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "").strip()
        print("[Stripe] create-payment-intent stripe.api_key:", stripe.api_key[:4] + "..." + stripe.api_key[-4:] if stripe.api_key else "MISSING")
        if not stripe.api_key:
            return jsonify({"success": False, "error": "Falta la clave secreta de Stripe en el servidor."}), 500
        if stripe.api_key.startswith("pk_"):
            return jsonify({"success": False, "error": "Clave de Stripe inválida: se detectó una clave pública pk_. Usa la clave secreta sk_."}), 500

        metadata = {"cantidad": str(cantidad)}
        if boleto_id is not None:
            metadata["boleto_id"] = str(boleto_id)
            metadata["evento_id"] = str(boletos[0]["evento_id"])
        else:
            metadata["evento_id"] = str(evento_id)

        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency="mxn",
            payment_method_types=["card"],
            metadata=metadata
        )

        return jsonify({"success": True, "client_secret": intent.client_secret, "amount": amount, "currency": "mxn"}), 200
    except Exception as e:
        print("[Stripe] create-payment-intent error:", str(e))
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        cursor.close()
        connection.close()

@app.route("/api/mis-ordenes", methods=["POST"])
def api_mis_ordenes():
    data = request.json
    result = obtener_ordenes_usuario(data.get("usuario_id"))
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/administrar-boletos", methods=["POST"])
def api_administrar_boletos():
    data = request.json
    evento_id = data.get("evento_id")
    
    result = administrar_boletos(evento_id)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/consultar-ventas", methods=["POST"])
def api_consultar_ventas():
    data = request.json
    organizador_id = data.get("organizador_id")
    
    result = consultar_ventas(organizador_id)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/validar-qr", methods=["POST"])
def api_validar_qr():
    data = request.json or {}
    codigo_qr = data.get("codigo_qr")
    
    if not codigo_qr or not str(codigo_qr).strip():
        return jsonify({"success": False, "error": "Código QR no proporcionado."}), 400

    qr_text = str(codigo_qr).strip()
    
    # Manejo de formatos manuales PEJE-BOLETO o PEJE-ORDEN
    if qr_text.startswith("PEJE-BOLETO-") or qr_text.startswith("PEJE-ORDEN-"):
        connection = db.get_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            # --- LÓGICA PARA BOLETO INDIVIDUAL ---
            if qr_text.startswith("PEJE-BOLETO-"):
                boleto_id = int(qr_text.split("-")[-1])
                
                # Consulta mejorada con JOIN para traer datos del procedimiento
                query = """
                    SELECT B.id, B.estado, B.orden_id, B.asiento, B.fechaEmision, B.evento_id, 
                           E.titulo AS nombre_evento, E.fecha AS fecha_evento
                    FROM Boletos B
                    INNER JOIN Eventos E ON B.evento_id = E.id
                    WHERE B.id = %s
                """
                cursor.execute(query, (boleto_id,))
                boleto = cursor.fetchone()

                if not boleto:
                    return jsonify({"success": False, "error": "Boleto no encontrado."}), 404
                
                if boleto["estado"] == "Usado":
                    return jsonify({
                        "success": True, 
                        "status": "already_used", 
                        "message": "Este boleto ya fue usado.",
                        "datos": boleto # Enviamos los datos para saber de quién era
                    }), 200

                # Marcar como usado
                result = marcar_usado(boleto_id)
                if not result["success"]:
                    return jsonify({"success": False, "error": result.get("error", "Error al actualizar.")}), 500

                # Lógica de cierre de orden
                cursor.execute("SELECT COUNT(*) AS total, SUM(estado = 'Usado') AS usados FROM Boletos WHERE orden_id = %s", (boleto["orden_id"],))
                counts = cursor.fetchone() or {"total": 0, "usados": 0}
                if counts.get("total") and counts.get("total") == counts.get("usados"):
                    cursor.execute("UPDATE Ordenes SET estado = 'Usado' WHERE id = %s", (boleto["orden_id"],))
                    connection.commit()

                return jsonify({
                    "success": True, 
                    "status": "validated", 
                    "message": "QR válido. Boleto marcado como usado.",
                    "nombre_evento": boleto["nombre_evento"],
                    "asiento": boleto["asiento"],
                    "fecha_emision": str(boleto["fechaEmision"]),
                    "evento_id": boleto["evento_id"],
                    "order_id": boleto["orden_id"]
                }), 200

            # --- LÓGICA PARA ORDEN COMPLETA ---
            if qr_text.startswith("PEJE-ORDEN-"):
                order_id = int(qr_text.split("-")[-1])
                
                # Buscamos el primer boleto disponible de esa orden con sus datos de evento
                query_orden = """
                    SELECT B.id, B.asiento, B.fechaEmision, B.evento_id, E.titulo AS nombre_evento
                    FROM Boletos B
                    INNER JOIN Eventos E ON B.evento_id = E.id
                    WHERE B.orden_id = %s AND B.estado != 'Usado' 
                    LIMIT 1
                """
                cursor.execute(query_orden, (order_id,))
                boleto = cursor.fetchone()

                if not boleto:
                    return jsonify({"success": True, "status": "already_used", "message": "Todos los boletos de esta orden ya están usados."}), 200

                result = marcar_usado(boleto["id"])
                
                cursor.execute("SELECT COUNT(*) AS total, SUM(estado = 'Usado') AS usados FROM Boletos WHERE orden_id = %s", (order_id,))
                counts = cursor.fetchone()
                if counts["total"] == counts["usados"]:
                    cursor.execute("UPDATE Ordenes SET estado = 'Usado' WHERE id = %s", (order_id,))
                    connection.commit()

                return jsonify({
                    "success": True, 
                    "status": "validated", 
                    "message": "QR de orden válido. Boleto marcado.",
                    "nombre_evento": boleto["nombre_evento"],
                    "asiento": boleto["asiento"],
                    "fecha_emision": str(boleto["fechaEmision"]),
                    "evento_id": boleto["evento_id"],
                    "order_id": order_id
                }), 200

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
        finally:
            cursor.close()
            connection.close()

    
    result = validar_qr(codigo_qr)
    if result["success"]:
        return jsonify(result), 200
    
    return jsonify(result), 400

@app.route("/api/actualizar-estado", methods=["POST"])
def api_actualizar_estado():
    data = request.json
    evento_id = data.get("evento_id")
    nuevo_estado = data.get("nuevo_estado")
    
    result = actualizar_estado(evento_id, nuevo_estado)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400

@app.route("/api/marcar-usado", methods=["POST"])
def api_marcar_usado():
    data = request.json
    boleto_id = data.get("boleto_id")
    
    result = marcar_usado(boleto_id)
    if result["success"]:
        return jsonify(result), 200
    return jsonify(result), 400



@app.route("/api/generar-boletos", methods=["POST"])
def api_generar_boletos():
    data = request.get_json()
    
    if not data:
        return jsonify({"success": False, "error": "No se recibieron datos"}), 400
        
    evento_id = data.get("evento_id")
    precio = data.get("precio")
    
    resultado = generar_boletos(evento_id, precio)
    return jsonify(resultado)


@app.route("/api/reportes/imprimir", methods=["POST"])
def api_imprimir_reportes():
    data = request.json
    tipo = data.get("tipo")

    try:
        if tipo == "ventas":
            result = generar_reporte_ventas(1)  # puedes ajustar el evento
        elif tipo == "asistencia":
            result = generar_reporte_asistencia(1)
        elif tipo == "pagos":
            result = generar_reporte_pagos()
        elif tipo == "all":
            ventas = generar_reporte_ventas(1)
            asistencia = generar_reporte_asistencia(1)
            pagos = generar_reporte_pagos()

            result = {
                "ventas": ventas.get("data", []),
                "asistencia": asistencia.get("data", []),
                "pagos": pagos.get("data", [])
            }
        else:
            return jsonify({"success": False, "error": "Tipo de reporte no válido"}), 400

        # Generar PDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)

        pdf.cell(200, 10, txt=f"Reporte: {tipo.upper()}", ln=True)

        if tipo == "all":
            for key, values in result.items():
                pdf.cell(200, 10, txt=f"--- {key.upper()} ---", ln=True)
                for row in values:
                    pdf.cell(200, 8, txt=str(row), ln=True)
        else:
            for row in result.get("data", []):
                pdf.cell(200, 8, txt=str(row), ln=True)

        output = io.BytesIO()
        pdf.output(output)
        output.seek(0)

        return send_file(output, download_name="reporte.pdf", as_attachment=False)

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500




@app.route("/api/ticket-qr/<int:boleto_id>", methods=["GET"])
def obtener_imagen_qr(boleto_id):
    # El contenido debe ser EXACTAMENTE el que espera tu validador
    contenido = f"PEJE-BOLETO-{boleto_id}"
    
    img = qrcode.make(contenido)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    
    return send_file(buf, mimetype='image/png')



@app.route("/api/validar-qr-procedimiento", methods=["POST"])
def api_procedimiento_qr():
    data = request.json
    codigo = data.get("codigoQR")
    # Llama a la función que creamos arriba
    respuesta = ejecutar_validar_qr_sp(codigo)
    return jsonify(respuesta)

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)