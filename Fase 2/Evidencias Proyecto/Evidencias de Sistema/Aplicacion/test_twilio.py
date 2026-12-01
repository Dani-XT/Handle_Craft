import os

from dotenv import load_dotenv
from twilio.rest import Client


load_dotenv()


def main():
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    whatsapp_from = os.getenv("TWILIO_WHATSAPP_FROM")
    whatsapp_to = os.getenv("HANDLEKRAFT_WHATSAPP_TO")
    content_sid = os.getenv("TWILIO_WHATSAPP_CONTENT_SID")

    faltantes = []

    if not account_sid:
        faltantes.append("TWILIO_ACCOUNT_SID")

    if not auth_token:
        faltantes.append("TWILIO_AUTH_TOKEN")

    if not whatsapp_from:
        faltantes.append("TWILIO_WHATSAPP_FROM")

    if not whatsapp_to:
        faltantes.append("HANDLEKRAFT_WHATSAPP_TO")

    if not content_sid:
        faltantes.append("TWILIO_WHATSAPP_CONTENT_SID")

    if faltantes:
        print("❌ Faltan variables en el archivo .env:")
        for variable in faltantes:
            print(f"   - {variable}")
        return

    try:
        client = Client(account_sid, auth_token)

        message = client.messages.create(
            to=whatsapp_to,
            from_=whatsapp_from,
            content_sid=content_sid,
        )

        print("✅ Mensaje enviado correctamente.")
        print(f"SID: {message.sid}")
        print(f"Estado inicial: {message.status}")

    except Exception as error:
        print("❌ Error al enviar WhatsApp:")
        print(error)


if __name__ == "__main__":
    main()