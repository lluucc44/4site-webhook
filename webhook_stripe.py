"""
4SITE — Webhook de Stripe
Recibe pagos confirmados y manda correo automático con código de acceso único.
"""

import os
import json
import random
import string
import smtplib
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, request, jsonify
import stripe

app = Flask(__name__)

# ── Configuración (variables de entorno en Render) ──
STRIPE_SECRET_KEY        = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET    = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
GMAIL_USER               = os.environ.get("GMAIL_USER", "luzangelica.riveracamacho@gmail.com")
GMAIL_APP_PASSWORD       = os.environ.get("GMAIL_APP_PASSWORD", "")
EMAIL_FROM               = os.environ.get("EMAIL_FROM", "hola@4site.mx")
EMAIL_FROM_NAME          = os.environ.get("EMAIL_FROM_NAME", "4SITE")

# IDs de productos en Stripe (los obtienes de tu dashboard)
PRODUCT_IDS = {
    os.environ.get("STRIPE_PRICE_BASIC",   ""): "BASIC",
    os.environ.get("STRIPE_PRICE_PRO",     ""): "PRO",
    os.environ.get("STRIPE_PRICE_PREMIUM", ""): "PREMIUM",
}

# Archivo donde guardamos los códigos generados
CODIGOS_FILE = "codigos_generados.json"

stripe.api_key = STRIPE_SECRET_KEY


# ── Funciones ──────────────────────────────────────────────────

def generar_codigo(tier):
    """Genera código único: BASIC-X7K2P"""
    chars = string.ascii_uppercase + string.digits
    sufijo = ''.join(random.choices(chars, k=5))
    return f"{tier}-{sufijo}"


def guardar_codigo(codigo, email, tier):
    """Guarda el código generado en JSON local"""
    try:
        if os.path.exists(CODIGOS_FILE):
            with open(CODIGOS_FILE, 'r') as f:
                data = json.load(f)
        else:
            data = {}

        data[codigo] = {
            "tier":       tier,
            "email":      email,
            "usado":      False,
            "generado":   datetime.datetime.now().isoformat(),
        }

        with open(CODIGOS_FILE, 'w') as f:
            json.dump(data, f, indent=2)

        return True
    except Exception as e:
        print(f"Error guardando código: {e}")
        return False


def enviar_correo(email_cliente, nombre_cliente, codigo, tier):
    """Manda correo con el código de acceso"""

    tier_info = {
        "BASIC":   {"nombre": "Básico",  "precio": "$99 MXN"},
        "PRO":     {"nombre": "PRO",     "precio": "$299 MXN"},
        "PREMIUM": {"nombre": "PREMIUM", "precio": "$999 MXN"},
    }.get(tier, {"nombre": tier, "precio": ""})

    asunto = "Tu análisis 4SITE está listo 📍"

    cuerpo_html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">

        <div style="background: #0047AB; padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 28px;">4SITE</h1>
            <p style="color: #00D4D4; margin: 5px 0 0; font-style: italic;">Don't guess. Foresee.</p>
        </div>

        <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">

            <p style="font-size: 16px;">Hola {nombre_cliente},</p>

            <p>Confirmamos tu compra del plan <strong>{tier_info['nombre']}</strong>. 
            Tu análisis de ubicación comercial con IA está listo.</p>

            <div style="background: white; border: 2px solid #0047AB; border-radius: 8px; 
                        padding: 20px; text-align: center; margin: 25px 0;">
                <p style="color: #666; margin: 0 0 8px; font-size: 14px;">Tu código de acceso:</p>
                <p style="font-size: 32px; font-weight: bold; color: #0047AB; 
                           letter-spacing: 4px; margin: 0;">{codigo}</p>
                <p style="color: #999; font-size: 12px; margin: 8px 0 0;">
                    Código de un solo uso — úsalo cuando estés listo
                </p>
            </div>

            <p style="font-weight: bold; margin-bottom: 10px;">¿Cómo usar tu análisis?</p>
            <ol style="line-height: 2;">
                <li>Entra a: <a href="https://4site-app-mx.streamlit.app" style="color: #0047AB;">
                    4site-app-mx.streamlit.app</a></li>
                <li>Ingresa tu código <strong>{codigo}</strong> en el campo de acceso</li>
                <li>Elige el modo de análisis y la dirección a evaluar</li>
                <li>Descarga tu reporte PDF completo al terminar</li>
            </ol>

            <div style="background: #E3F2FD; border-radius: 6px; padding: 15px; margin: 20px 0;">
                <p style="margin: 0; font-size: 14px; color: #0047AB;">
                    💡 <strong>Tip:</strong> Analiza tu ubicación con calma — 
                    el análisis tarda aproximadamente 2-3 minutos en generarse.
                </p>
            </div>

            <p>Cualquier duda estamos aquí.</p>

            <p>Saludos,<br>
            <strong>Equipo 4SITE</strong><br>
            <a href="mailto:hola@4site.mx" style="color: #0047AB;">hola@4site.mx</a></p>

        </div>

        <p style="text-align: center; color: #999; font-size: 12px; margin-top: 15px;">
            © 2026 4SITE — Todos los derechos reservados
        </p>
    </div>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"]    = f"{EMAIL_FROM_NAME} <{EMAIL_FROM}>"
        msg["To"]      = email_cliente

        msg.attach(MIMEText(cuerpo_html, "html"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(EMAIL_FROM, email_cliente, msg.as_string())

        print(f"✅ Correo enviado a {email_cliente} con código {codigo}")
        return True

    except Exception as e:
        print(f"❌ Error enviando correo: {e}")
        return False


def obtener_tier_por_precio(price_id):
    """Determina el tier según el price_id de Stripe"""
    return PRODUCT_IDS.get(price_id, None)


# ── Endpoints ──────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "4SITE Webhook activo", "version": "1.0"})


@app.route("/webhook", methods=["POST"])
def webhook():
    payload   = request.data
    sig_header = request.headers.get("Stripe-Signature")

    # Verificar firma de Stripe
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        return jsonify({"error": "Payload inválido"}), 400
    except stripe.error.SignatureVerificationError:
        return jsonify({"error": "Firma inválida"}), 400

    # Solo procesar pagos completados
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]

        email_cliente  = session.get("customer_details", {}).get("email", "")
        nombre_cliente = session.get("customer_details", {}).get("name", "Cliente")

        # Obtener el precio comprado
        line_items = stripe.checkout.Session.list_line_items(session["id"])
        tier = None
        for item in line_items.get("data", []):
            price_id = item.get("price", {}).get("id", "")
            tier = obtener_tier_por_precio(price_id)
            if tier:
                break

        if not tier:
            print(f"⚠️ No se reconoció el tier para session {session['id']}")
            return jsonify({"status": "tier no reconocido"}), 200

        if not email_cliente:
            print(f"⚠️ No hay email del cliente en session {session['id']}")
            return jsonify({"status": "sin email"}), 200

        # Generar código único
        codigo = generar_codigo(tier)

        # Guardar código
        guardar_codigo(codigo, email_cliente, tier)

        # Enviar correo
        enviar_correo(email_cliente, nombre_cliente, codigo, tier)

        print(f"✅ Procesado: {tier} → {email_cliente} → {codigo}")

    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
