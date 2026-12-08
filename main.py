"""Inicializa o aplicativo Kaio com autenticação e dados reais do Supabase."""

import logging
import os

import flet as ft

from controllers.controle_autenticacao import ControleAutenticacao
from controllers.controle_musica import ControleMusica
from models.connect_supabase import conectar_supabase


def main(page: ft.Page):
    page.title = "Kaio • Música"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#101114"
    page.padding = 0

    try:
        cliente = conectar_supabase()
    except Exception:
        logging.exception("Não foi possível conectar ao Supabase.")
        page.clean()
        page.add(
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                padding=32,
                content=ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color="#F76C3B"),
                        ft.Text("Configuração inválida", size=26, weight=ft.FontWeight.BOLD),
                        ft.Text("Revise SUPABASE_URL e SUPABASE_KEY no arquivo .env.", text_align=ft.TextAlign.CENTER),
                    ],
                ),
            )
        )
        return

    musica = ControleMusica(page, cliente)
    autenticacao = ControleAutenticacao(
        page,
        cliente,
        ao_autenticar=lambda usuario: musica.abrir(usuario),
    )

    autenticacao.mostrar_login()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    porta_render = os.environ.get("PORT")
    if porta_render:
        ft.run(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=int(porta_render))
    else:
        ft.run(main, view=ft.AppView.FLET_APP)
