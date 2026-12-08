"""Validações do cadastro no armazenamento local."""

import re


def validar_email(email: str) -> str:
    email = (email or "").strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return ""
    return email


def validar_cadastro(nome: str, email: str, senha: str, confirmacao: str):
    nome = " ".join((nome or "").split())
    email = validar_email(email)
    if len(nome) < 3 or len(nome) > 80:
        return None, "Informe seu nome completo."
    if not email:
        return None, "Informe um e-mail válido."
    if len(senha or "") < 12:
        return None, "A senha precisa ter pelo menos 12 caracteres."
    if not any(c.isalpha() for c in senha):
        return None, "A senha precisa conter uma letra."
    if not any(c.isdigit() for c in senha):
        return None, "A senha precisa conter um número."
    if not any(not c.isalnum() for c in senha):
        return None, "A senha precisa conter um símbolo."
    if senha != confirmacao:
        return None, "As senhas não coincidem."
    return {"nome": nome, "email": email, "senha": senha}, ""
