"""Configuração e conexão com o cliente público do Supabase."""

import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from supabase import Client, create_client


def conectar_supabase() -> Client:
    """Lê variáveis locais/de hospedagem e rejeita configuração insegura."""
    load_dotenv()
    url = (os.getenv("SUPABASE_URL") or "").strip().rstrip("/")
    chave = (os.getenv("SUPABASE_KEY") or "").strip()
    if not url or not chave:
        raise ValueError("Configure SUPABASE_URL e SUPABASE_KEY.")
    if chave.startswith("sb_secret_"):
        raise ValueError("Use somente a chave pública Publishable/anon.")
    partes = urlparse(url)
    if partes.scheme != "https" or not partes.netloc or "/rest/v1" in partes.path:
        raise ValueError("SUPABASE_URL deve ser a URL HTTPS base do projeto.")
    return create_client(url, chave)
