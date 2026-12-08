"""Valida dados fornecidos durante o cadastro e a confirmação de conta."""

import re


def validar_email(email: str) -> str:
    email_limpo = (email or "").strip().lower()
    if len(email_limpo) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email_limpo
    ):
        return ""
    return email_limpo


def requisitos_senha(senha: str, confirmacao: str) -> dict[str, bool]:
    senha = senha or ""
    return {
        "comprimento": len(senha) >= 12,
        "letra": any(letra.isalpha() for letra in senha),
        "numero": any(letra.isdigit() for letra in senha),
        "especial": any(not letra.isalnum() and not letra.isspace() for letra in senha),
        "confirmacao": bool(confirmacao) and senha == confirmacao,
    }


def validar_cadastro(nome: str, email: str, senha: str, confirmacao: str):
    nome_limpo = " ".join((nome or "").split())
    email_limpo = validar_email(email)
    if len(nome_limpo) < 3 or len(nome_limpo) > 80 or len(nome_limpo.split()) < 2:
        return None, "Informe seu nome completo (de 3 a 80 caracteres)."
    if not email_limpo:
        return None, "Informe um e-mail válido."
    validacoes = requisitos_senha(senha, confirmacao)
    mensagens = (
        ("comprimento", "A senha precisa ter pelo menos 12 caracteres."),
        ("letra", "A senha precisa conter pelo menos uma letra."),
        ("numero", "A senha precisa conter pelo menos um número."),
        ("especial", "A senha precisa conter pelo menos um caractere especial."),
        ("confirmacao", "As senhas não coincidem."),
    )
    for requisito, mensagem in mensagens:
        if not validacoes[requisito]:
            return None, mensagem
    return {"nome": nome_limpo, "email": email_limpo}, ""
