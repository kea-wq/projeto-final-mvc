"""Aplicação totalmente local: contas, músicas e favoritos."""

from types import SimpleNamespace
from pathlib import Path

import flet as ft
import flet_audio as fta

from models.armazenamento_local import BancoLocal
from models.model_musica import validar_arquivo_mp3, validar_metadados
from models.usuario_local import validar_cadastro
from views.tela_musica import mostrar_tela_musica
from views.telas_autenticacao import mostrar_cadastro, mostrar_login


class ControleLocal:
    def __init__(self, page: ft.Page):
        self.page = page
        self.banco = BancoLocal()
        self.usuario = None
        self.faixas = []
        self.favoritos = set()
        self.secao = "feed"
        self.faixa_atual = None
        self.posicao_ms = 0
        self.duracao_ms = 0
        self.tocando = False
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)
        self.audio = fta.Audio(
            src="",
            autoplay=True,
            on_state_change=self._estado_audio_alterado,
            on_position_change=self._posicao_audio_alterada,
            on_duration_change=self._duracao_audio_alterada,
        )
        self.page.services.append(self.audio)
        self.fila = []
        self.indice_faixa = -1

    def mensagem(self, texto: str, erro: bool = False):
        barra = ft.SnackBar(
            content=ft.Text(texto, color=ft.Colors.WHITE),
            bgcolor="#B3261E" if erro else "#276749",
        )
        self.page.overlay.append(barra)
        barra.open = True
        self.page.update()

    def iniciar(self):
        self.mostrar_login()

    def mostrar_login(self):
        mostrar_login(
            self.page,
            self.entrar,
            self.mostrar_cadastro,
        )

    def mostrar_cadastro(self):
        mostrar_cadastro(self.page, self.cadastrar, self.mostrar_login)

    async def entrar(self, email: str, senha: str):
        usuario, erro, codigo = self.banco.entrar(email, senha)
        if usuario is None:
            self.mensagem(erro, erro=True)
            return
        self.usuario = usuario
        self.abrir()

    async def cadastrar(self, nome: str, email: str, senha: str, confirmacao: str):
        dados, erro = validar_cadastro(nome, email, senha, confirmacao)
        if erro:
            self.mensagem(erro, erro=True)
            return
        usuario_id, erro, codigo = self.banco.cadastrar(dados["nome"], dados["email"], senha)
        if usuario_id is None:
            self.mensagem(erro, erro=True)
            return
        usuario, erro, codigo = self.banco.entrar(dados["email"], senha)
        if usuario is None:
            self.mensagem(erro, erro=True)
            return
        self.usuario = usuario
        self.mensagem("Conta criada com sucesso!")
        self.abrir()

    def abrir(self):
        self._carregar()
        self.mostrar("feed")

    def _carregar(self):
        self.faixas = self.banco.listar_musicas()
        for faixa in self.faixas:
            faixa["audio_url"] = self.banco.caminho_musica(faixa["nome_arquivo"])
        self.favoritos = self.banco.listar_favoritos(str(self.usuario["id"]))

    def mostrar(self, secao: str):
        self.secao = secao
        mostrar_tela_musica(
            self.page,
            secao,
            self.faixas,
            self.favoritos,
            {"nome": self.usuario["nome"]},
            str(self.usuario["email"]),
            str(self.usuario["id"]),
            self.file_picker,
            self.alternar_favorito,
            self.tocar,
            self.preparar_upload,
            self.excluir,
            self.mostrar,
            self.sair,
            False,
            self.alterar_nome,
            self.editar_faixa,
            self.faixa_atual,
            self.posicao_ms,
            self.duracao_ms,
            self.tocando,
            self.pausar,
            self.retomar,
            self.buscar_posicao,
            self.faixa_anterior,
            self.faixa_proxima,
        )

    async def alternar_favorito(self, faixa: dict):
        self.banco.alternar_favorito(str(self.usuario["id"]), int(faixa["id"]))
        self.favoritos = self.banco.listar_favoritos(str(self.usuario["id"]))
        self.mostrar(self.secao)

    async def tocar(self, faixa: dict):
        if self.secao == "favoritos":
            self.fila = [item for item in self.faixas if item["id"] in self.favoritos]
        elif self.secao == "perfil":
            self.fila = [item for item in self.faixas if str(item.get("user_id")) == str(self.usuario["id"])]
        else:
            self.fila = list(self.faixas)
        if not self.fila:
            self.fila = [faixa]
        indice = next((i for i, item in enumerate(self.fila) if item["id"] == faixa["id"]), 0)
        await self._tocar_indice(indice)

    async def _tocar_indice(self, indice: int):
        if not self.fila:
            return
        indice = max(0, min(indice, len(self.fila) - 1))
        faixa = self.fila[indice]
        caminho = Path(faixa["audio_url"])
        if not caminho.exists():
            self.mensagem("Arquivo de áudio não encontrado.", erro=True)
            return
        await self.audio.pause()
        self.indice_faixa = indice
        self.faixa_atual = faixa
        self.posicao_ms = 0
        self.duracao_ms = 0
        self.tocando = True
        self.audio.autoplay = True
        self.audio.src = caminho.as_uri()
        self.page.update()
        import asyncio
        await asyncio.sleep(0.25)
        try:
            await asyncio.wait_for(self.audio.play(position=0), timeout=3)
        except TypeError:
            try:
                await asyncio.wait_for(self.audio.play(), timeout=3)
            except Exception:
                pass
        except Exception:
            pass
        self.mostrar(self.secao)

    async def preparar_upload(self, titulo: str, artista: str):
        dados, erro = validar_metadados(titulo, artista)
        if erro:
            self.mensagem(erro, erro=True)
            return
        arquivos = await self.file_picker.pick_files(
            allow_multiple=False,
            allowed_extensions=["mp3"],
            with_data=True,
        )
        if not arquivos:
            return
        arquivo = arquivos[0]
        conteudo = arquivo.bytes
        if conteudo is None and arquivo.path:
            conteudo = Path(arquivo.path).read_bytes()
        nome, erro = validar_arquivo_mp3(arquivo.name, conteudo or b"")
        if erro:
            self.mensagem(erro, erro=True)
            return
        try:
            self.banco.enviar_musica(
                str(self.usuario["id"]),
                dados["titulo"],
                dados["artista"],
                nome,
                conteudo,
            )
            self._carregar()
            self.mostrar("feed")
            self.mensagem("Música enviada com sucesso!")
        except Exception:
            self.mensagem("Não foi possível enviar a música.", erro=True)

    async def excluir(self, faixa: dict):
        try:
            self.banco.excluir_musica(str(self.usuario["id"]), int(faixa["id"]))
            self._carregar()
            self.mostrar("perfil")
            self.mensagem("Música excluída.")
        except Exception as erro:
            self.mensagem(str(erro), erro=True)

    async def sair(self):
        await self.audio.pause()
        self.usuario = None
        self.faixas = []
        self.favoritos = set()
        self.mostrar_login()

    async def _estado_audio_alterado(self, evento):
        from flet_audio import AudioState
        self.tocando = evento.state == AudioState.PLAYING
        if evento.state == AudioState.COMPLETED:
            proximo = self.indice_faixa + 1
            if proximo < len(self.fila):
                await self._tocar_indice(proximo)
        self.mostrar(self.secao)

    async def _posicao_audio_alterada(self, evento):
        self.posicao_ms = int(getattr(evento, "position", 0))
        self.mostrar(self.secao)

    async def _duracao_audio_alterada(self, evento):
        duracao = getattr(evento, "duration", None)
        self.duracao_ms = int(duracao.in_milliseconds) if duracao else 0
        self.mostrar(self.secao)

    async def pausar(self):
        import asyncio
        try:
            await asyncio.wait_for(self.audio.pause(), timeout=3)
        except Exception:
            pass
        self.tocando = False
        self.mostrar(self.secao)

    async def retomar(self):
        import asyncio
        try:
            await asyncio.wait_for(self.audio.play(), timeout=3)
        except Exception:
            pass
        self.tocando = True
        self.mostrar(self.secao)

    async def buscar_posicao(self, milissegundos: int):
        await self.audio.seek(milissegundos)
        self.posicao_ms = milissegundos
        self.mostrar(self.secao)

    async def faixa_anterior(self):
        if not self.fila:
            return
        await self._tocar_indice(max(0, self.indice_faixa - 1))

    async def faixa_proxima(self):
        if not self.fila:
            return
        await self._tocar_indice(min(len(self.fila) - 1, self.indice_faixa + 1))

    async def alterar_nome(self, novo_nome: str):
        nome = " ".join((novo_nome or "").split())
        if len(nome) < 3 or len(nome) > 80:
            self.mensagem("O nome deve ter entre 3 e 80 caracteres.", erro=True)
            return
        self.banco.atualizar_nome_usuario(str(self.usuario["id"]), nome)
        self.usuario["nome"] = nome
        self.mensagem("Nome atualizado.")
        self.mostrar("perfil")

    async def editar_faixa(self, faixa: dict, novo_titulo: str):
        titulo = " ".join((novo_titulo or "").split())
        if len(titulo) < 2 or len(titulo) > 100:
            self.mensagem("O nome da música deve ter entre 2 e 100 caracteres.", erro=True)
            return
        try:
            self.banco.editar_musica(str(self.usuario["id"]), int(faixa["id"]), titulo)
            self._carregar()
            self.mostrar("perfil")
            self.mensagem("Nome da música atualizado.")
        except Exception as erro:
            self.mensagem(str(erro), erro=True)

    async def proxima_faixa(self):
        if not self.fila:
            self.mensagem("A fila de reprodução está vazia.")
            return
        self.indice_faixa = (self.indice_faixa + 1) % len(self.fila)
        faixa = self.fila[self.indice_faixa]
        await self.tocar(faixa)

    async def faixa_anterior(self):
        if not self.fila:
            self.mensagem("A fila de reprodução está vazia.")
            return
        self.indice_faixa = (self.indice_faixa - 1) % len(self.fila)
        faixa = self.fila[self.indice_faixa]
        await self.tocar(faixa)
