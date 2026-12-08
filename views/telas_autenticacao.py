"""Telas de login e cadastro."""

import flet as ft

from models.model_usuario import requisitos_senha

FUNDO = "#101114"
PAINEL = "#1A1B20"
DESTAQUE = "#F76C3B"


def _campo(label: str, **kwargs):
    return ft.TextField(
        label=label,
        border_radius=12,
        bgcolor="#222329",
        border_color="#393A42",
        **kwargs,
    )


def _layout(page: ft.Page, titulo: str, subtitulo: str, controles):
    page.clean()
    page.appbar = None
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO
    page.add(
        ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            padding=24,
            content=ft.Container(
                width=440,
                padding=32,
                border_radius=22,
                bgcolor=PAINEL,
                content=ft.Column(
                    tight=True,
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Icon(ft.Icons.MUSIC_NOTE, size=42, color=DESTAQUE),
                        ft.Text("KAIO", size=13, weight=ft.FontWeight.BOLD, color=DESTAQUE, text_align=ft.TextAlign.CENTER),
                        ft.Text(titulo, size=28, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                        ft.Text(subtitulo, color="#A8A9B2", text_align=ft.TextAlign.CENTER),
                        *controles,
                    ],
                ),
            ),
        )
    )


def mostrar_login(page, ao_entrar, abrir_cadastro):
    email = _campo("E-mail", keyboard_type=ft.KeyboardType.EMAIL, autofocus=True)
    senha = _campo("Senha", password=True, can_reveal_password=True)

    async def entrar(_):
        await ao_entrar(email.value, senha.value)

    _layout(
        page,
        "Sua música começa aqui",
        "Entre para descobrir, compartilhar e salvar faixas.",
        [
            email,
            senha,
            ft.Button(content="Entrar", icon=ft.Icons.LOGIN, on_click=entrar, bgcolor=DESTAQUE, color="#111111", height=48),
            ft.TextButton(content="Criar uma conta", on_click=lambda _: abrir_cadastro()),
        ],
    )


def mostrar_cadastro(page, ao_cadastrar, abrir_login):
    nome = _campo("Nome completo", max_length=80)
    email = _campo("E-mail", keyboard_type=ft.KeyboardType.EMAIL)
    senha = _campo("Senha", password=True, can_reveal_password=True)
    confirmacao = _campo("Confirmar senha", password=True, can_reveal_password=True)
    dica = ft.Text(
        "Use pelo menos 12 caracteres, incluindo letra, número e símbolo.",
        size=12,
        color="#A8A9B2",
    )

    def atualizar(_):
        requisitos = requisitos_senha(senha.value, confirmacao.value)
        dica.value = "Senha forte: " + ("✓" if requisitos["comprimento"] else "○") + " 12+ caracteres  "
        dica.value += ("✓" if requisitos["letra"] else "○") + " letra  "
        dica.value += ("✓" if requisitos["numero"] else "○") + " número  "
        dica.value += ("✓" if requisitos["especial"] else "○") + " símbolo  "
        dica.value += ("✓" if requisitos["confirmacao"] else "○") + " confirmação"
        page.update()

    senha.on_change = atualizar
    confirmacao.on_change = atualizar

    async def cadastrar(_):
        await ao_cadastrar(nome.value, email.value, senha.value, confirmacao.value)

    _layout(
        page,
        "Crie sua conta",
        "Informe seus dados para criar sua conta.",
        [
            nome,
            email,
            senha,
            confirmacao,
            dica,
            ft.Button(content="Criar conta", icon=ft.Icons.PERSON_ADD, on_click=cadastrar, bgcolor=DESTAQUE, color="#111111", height=48),
            ft.TextButton(content="Já tenho uma conta", on_click=lambda _: abrir_login()),
        ],
    )
