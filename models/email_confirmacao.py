"""Envia códigos de confirmação por SMTP de forma segura."""

import os
import smtplib
import ssl
from email.message import EmailMessage

from dotenv import load_dotenv


def enviar_codigo_confirmacao(destinatario: str, codigo: str) -> None:
    load_dotenv()
    remetente = (os.getenv("SMTP_EMAIL") or os.getenv("SMTP_USER") or "").strip()
    senha = (os.getenv("SMTP_PASSWORD") or os.getenv("SMTP_APP_PASSWORD") or "").strip()
    host = (os.getenv("SMTP_HOST") or "smtp.gmail.com").strip()
    porta = int(os.getenv("SMTP_PORT") or "465")

    if not remetente or not senha:
        raise RuntimeError(
            "Configure SMTP_EMAIL e SMTP_PASSWORD no arquivo .env."
        )

    mensagem = EmailMessage()
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    mensagem["Subject"] = "Seu código de confirmação - Kaio"
    mensagem.set_content(
        f"Seu código de confirmação do Kaio é: {codigo}\n\n"
        "Digite este código no aplicativo para ativar sua conta.\n"
        "Se você não solicitou este cadastro, ignore esta mensagem."
    )
    mensagem.add_alternative(
        f"""<!doctype html>
<html lang="pt-BR"><body style="margin:0;padding:32px;background:#101114;font-family:Arial,sans-serif;color:#f5f5f6">
<div style="max-width:480px;margin:auto;padding:32px;border-radius:16px;background:#1a1b20;text-align:center">
<p style="color:#f76c3b;font-weight:bold">KAIO</p>
<h1>Confirme seu e-mail</h1>
<p>Use o código abaixo no aplicativo:</p>
<div style="display:inline-block;margin:12px;padding:16px 24px;border-radius:12px;background:#292a31;color:#f76c3b;font-size:32px;font-weight:bold;letter-spacing:8px">{codigo}</div>
<p style="color:#a8a9b2">Se você não criou uma conta no Kaio, ignore esta mensagem.</p>
</div></body></html>""",
        subtype="html",
    )

    contexto = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, porta, context=contexto, timeout=20) as servidor:
        servidor.login(remetente, senha)
        servidor.send_message(mensagem)
