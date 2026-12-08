import asyncio
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from flet_audio import AudioState

from controllers.controle_autenticacao import ControleAutenticacao
from controllers.controle_musica import ControleMusica
from views.tela_musica import _cartao_faixa, mostrar_tela_musica


class PaginaFalsa:
    def __init__(self):
        self.overlay = []
        self.services = []
        self.controls = []
        self.navegacao = []

    def clean(self):
        self.controls.clear()

    def add(self, *controls):
        self.controls.extend(controls)

    def update(self):
        pass

    def show_dialog(self, dialog):
        self.dialog = dialog

    def pop_dialog(self):
        return getattr(self, "dialog", None)

    def navigate(self, route):
        self.navegacao.append(route)


class AudioFalso:
    def __init__(self):
        self.src = ""
        self.tocadas = []

    async def pause(self):
        pass

    async def play(self):
        self.tocadas.append(self.src)


class SeletorFalso:
    async def pick_files(self, **_):
        return [SimpleNamespace(name="faixa.mp3", bytes=b"ID3conteudo", path=None)]


class TestFluxosMusicais(unittest.TestCase):
    def test_perfil_mostra_apenas_faixas_do_usuario(self):
        page = PaginaFalsa()
        faixas = [
            {"id": 1, "user_id": "usuario-atual", "titulo": "Minha faixa", "artista": "Ana"},
            {"id": 2, "user_id": "outro-usuario", "titulo": "Faixa alheia", "artista": "Bia"},
        ]
        mostrar_tela_musica(
            page,
            "perfil",
            faixas,
            set(),
            {"nome": "Ana"},
            "ana@example.com",
            "usuario-atual",
            object(),
            lambda _: None,
            lambda _: None,
            lambda *_: None,
            lambda _: None,
            lambda _: None,
            lambda _: None,
        )

        texto = repr(page.controls[0])
        self.assertIn("Minha faixa", texto)
        self.assertNotIn("Faixa alheia", texto)

    def test_exclusao_so_acontece_apos_confirmacao(self):
        page = PaginaFalsa()
        excluidas = []
        faixa = {"id": 1, "titulo": "Minha faixa", "artista": "Ana"}

        async def excluir(musica):
            excluidas.append(musica)

        cartao = _cartao_faixa(
            page,
            faixa,
            False,
            True,
            lambda _: None,
            lambda _: None,
            excluir,
        )
        botao_excluir = cartao.content.controls[1].controls[-1]
        botao_excluir.on_click(None)
        self.assertEqual(excluidas, [])

        asyncio.run(page.dialog.actions[1].on_click(None))
        self.assertEqual(excluidas, [faixa])

    def test_favoritos_tocam_em_sequencia_na_secao_atual(self):
        controle = ControleMusica(PaginaFalsa(), None)
        controle.usuario = SimpleNamespace(id="usuario-atual")
        controle.secao = "favoritos"
        controle.favoritos = {1, 3}
        controle.faixas = [
            {"id": 1, "user_id": "usuario-atual", "audio_url": "um.mp3"},
            {"id": 2, "user_id": "outro-usuario", "audio_url": "dois.mp3"},
            {"id": 3, "user_id": "usuario-atual", "audio_url": "tres.mp3"},
        ]
        controle.audio = AudioFalso()

        asyncio.run(controle.tocar(controle.faixas[0]))
        asyncio.run(
            controle._estado_audio_alterado(
                SimpleNamespace(state=AudioState.COMPLETED)
            )
        )

        self.assertEqual(controle.audio.tocadas, ["um.mp3", "tres.mp3"])

    def test_upload_processa_o_arquivo_retorno_do_seletor(self):
        controle = ControleMusica(PaginaFalsa(), None)
        controle.usuario = SimpleNamespace(id="usuario-atual")
        controle.file_picker = SeletorFalso()
        controle.carregar = lambda: None
        controle.mostrar = lambda _: None
        controle.mensagem = lambda *_args, **_kwargs: None

        class RepositorioFalso:
            faixa_enviada = None

            def enviar_faixa(self, *dados):
                self.faixa_enviada = dados

        controle.repositorio = RepositorioFalso()
        asyncio.run(controle.preparar_upload("Minha faixa", "Ana"))

        self.assertEqual(
            controle.repositorio.faixa_enviada,
            ("Minha faixa", "Ana", "faixa.mp3", b"ID3conteudo"),
        )

    def test_codigo_digitado_na_pagina_inicial_confirma_email(self):
        usuario = object()

        class AuthFalsa:
            chamada = None

            def verify_otp(self, dados):
                self.chamada = dados
                return SimpleNamespace(user=usuario)

        cliente = SimpleNamespace(auth=AuthFalsa())
        autenticado = []
        page = PaginaFalsa()
        controle = ControleAutenticacao(page, cliente, autenticado.append)

        asyncio.run(
            controle.confirmar_codigo_com_email(
                "ana@example.com",
                "123456",
            )
        )

        self.assertEqual(
            cliente.auth.chamada,
            {"email": "ana@example.com", "token": "123456", "type": "signup"},
        )
        self.assertEqual(autenticado, [usuario])

    def test_cadastro_supabase_envia_confirmacao(self):
        class AuthFalsa:
            def sign_up(self, dados):
                self.dados = dados
                return SimpleNamespace(user=SimpleNamespace(), session=None)

            def resend(self, dados):
                self.dados_resend = dados

        cliente = SimpleNamespace(auth=AuthFalsa())
        page = PaginaFalsa()
        autenticar = []
        controle = ControleAutenticacao(page, cliente, autenticar.append)

        asyncio.run(controle.cadastrar("Ana Silva", "ana@example.com", "Musica#2026abc", "Musica#2026abc"))

        self.assertEqual(cliente.auth.dados["email"], "ana@example.com")


if __name__ == "__main__":
    unittest.main()
