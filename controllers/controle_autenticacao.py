"""Coordena login e cadastro."""

import logging

import flet as ft

from models.model_usuario import validar_cadastro, validar_email
from views.telas_autenticacao import mostrar_cadastro, mostrar_login


class ControleAutenticacao:
    def __init__(self, page: ft.Page, cliente, ao_autenticar):
        self.page = page
        self.cliente = cliente
        self.ao_autenticar = ao_autenticar
        self.email_pendente = ""

    def mensagem(self, texto: str, erro: bool = False):
        aviso = ft.SnackBar(
            content=ft.Text(texto, color=ft.Colors.WHITE),
            bgcolor="#B3261E" if erro else "#276749",
        )
        self.page.overlay.append(aviso)
        aviso.open = True
        self.page.update()

    def mostrar_login(self):
        mostrar_login(
            self.page,
            self.entrar,
            self.mostrar_cadastro,
        )

    def mostrar_cadastro(self):
        mostrar_cadastro(self.page, self.cadastrar, self.mostrar_login)

    async def entrar(self, email: str, senha: str):
        email_validado = validar_email(email)
        if not email_validado or not senha:
            self.mensagem("E-mail ou senha inválidos.", erro=True)
            return
        try:
            resposta = self.cliente.auth.sign_in_with_password(
                {"email": email_validado, "password": senha}
            )
            if not resposta.user:
                self.mensagem("E-mail ou senha inválidos.", erro=True)
                return
            self.ao_autenticar(resposta.user)
        except Exception:
            logging.exception("Falha ao entrar na conta.")
            self.mensagem("E-mail ou senha inválidos.", erro=True)

    async def cadastrar(self, nome: str, email: str, senha: str, confirmacao: str):
        dados, erro = validar_cadastro(nome, email, senha, confirmacao)
        if erro:
            self.mensagem(erro, erro=True)
            return
        try:
            resposta = self.cliente.auth.sign_up(
                {
                    "email": dados["email"],
                    "password": senha,
                    "options": {"data": {"full_name": dados["nome"]}},
                }
            )
            if resposta.user and resposta.session:
                self.ao_autenticar(resposta.user)
                return
            if not resposta.user:
                self.mensagem("Não foi possível criar a conta. Tente novamente.", erro=True)
                return
            self.email_pendente = dados["email"]
            self.mensagem("Cadastro realizado com sucesso!")
            self.mostrar_login()
        except Exception:
            logging.exception("Falha ao cadastrar usuário.")
            self.mensagem("Não foi possível criar a conta. Confira os dados e tente novamente.", erro=True)

    async def sair(self):
        try:
            self.cliente.auth.sign_out()
        except Exception:
            logging.exception("Falha ao encerrar a sessão Supabase.")
            self.mensagem("Não foi possível encerrar a sessão. Tente novamente.", erro=True)
            return
        self.mostrar_login()

    async def confirmar_codigo_com_email(self, email: str, codigo: str):
        email_validado = validar_email(email)
        if not email_validado:
            self.mensagem("Informe o e-mail usado no cadastro.", erro=True)
            return
        token = (codigo or "").strip()
        if len(token) != 6 or not token.isdigit():
            self.mensagem("Digite o código de 6 números enviado por e-mail.", erro=True)
            return
        try:
            resposta = self.cliente.auth.verify_otp(
                {"email": email_validado, "token": token, "type": "signup"}
            )
            if not resposta.user:
                self.mensagem("Código inválido ou expirado. Tente novamente.", erro=True)
                return
            self.ao_autenticar(resposta.user)
        except Exception:
            logging.exception("Falha ao confirmar o e-mail.")
            self.mensagem("Código inválido ou expirado. Tente novamente.", erro=True)
