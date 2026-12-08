"""Validação de metadados e conteúdo de faixas MP3."""

import re
from pathlib import PurePath

TAMANHO_MAXIMO = 15 * 1024 * 1024


def validar_metadados(titulo: str, artista: str):
    titulo_limpo = " ".join((titulo or "").split())
    artista_limpo = " ".join((artista or "").split())
    if not 2 <= len(titulo_limpo) <= 100:
        return None, "O título deve ter entre 2 e 100 caracteres."
    if not 2 <= len(artista_limpo) <= 80:
        return None, "O artista deve ter entre 2 e 80 caracteres."
    return {"titulo": titulo_limpo, "artista": artista_limpo}, ""


def validar_arquivo_mp3(nome: str, conteudo: bytes):
    nome_limpo = PurePath(nome or "").name
    if not nome_limpo.lower().endswith(".mp3"):
        return "", "Envie um arquivo com extensão .mp3."
    if not conteudo or len(conteudo) > TAMANHO_MAXIMO:
        return "", "O arquivo deve ter até 15 MB."
    cabecalho_mp3 = conteudo.startswith(b"ID3") or (
        len(conteudo) > 1
        and conteudo[0] == 0xFF
        and (conteudo[1] & 0xE0) == 0xE0
    )
    if not cabecalho_mp3:
        return "", "O conteúdo do arquivo não parece ser um MP3 válido."
    nome_seguro = re.sub(r"[^A-Za-z0-9._-]", "_", nome_limpo)
    return nome_seguro, ""
