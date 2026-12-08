"""Coordena o feed, favoritos, uploads MP3 e perfil do usuário."""

import logging
from pathlib import Path

import flet as ft
import flet_audio as fta
from flet_audio import AudioState

from models.model_musica import validar_arquivo_mp3, validar_metadados
from models.repositorio_musica import RepositorioMusica
from views.tela_musica import mostrar_tela_musica


class ControleMusica:
    def __init__(self, page: ft.Page, cliente):
        self.page = page
        self.cliente = cliente
        self.usuario = None
        self.repositorio = None
        self.faixas = []
        self.favoritos = set()
        self.perfil = {}
        self.secao = "feed"
        self.fila = []
        self.indice_faixa = -1
        self.audio = fta.Audio(
            src="",
            autoplay=True,
            on_loaded=self._audio_carregado,
            on_state_change=self._estado_audio_alterado,
            on_position_change=self._posicao_audio_alterada,
            on_duration_change=self._duracao_audio_alterada,
        )
        self.page.services.append(self.audio)
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)
        self.dados_upload = ("", "")
        self.faixa_atual = None
        self.posicao_ms = 0
        self.duracao_ms = 0
        self.tocando = False
        self.reproducao_pendente = False

    def mensagem(self, texto: str, erro: bool = False):
        aviso = ft.SnackBar(
            content=ft.Text(texto, color=ft.Colors.WHITE),
            bgcolor="#B3261E" if erro else "#276749",
        )
        self.page.overlay.append(aviso)
        aviso.open = True
        self.page.update()

    def abrir(self, usuario):
        self.usuario = usuario
        self.repositorio = RepositorioMusica(self.cliente, str(usuario.id))
        self.carregar()
        self.mostrar("feed")

    def carregar(self):
        try:
            self.faixas = self.repositorio.listar_faixas()
            self.favoritos = self.repositorio.listar_favoritos()
            self.perfil = self.repositorio.listar_perfil()
        except Exception:
            logging.exception("Falha ao carregar o feed de músicas.")
            self.mensagem("Não foi possível carregar as músicas. Tente novamente.", erro=True)

    def mostrar(self, secao: str):
        if self.usuario is None or self.repositorio is None:
            return
        self.secao = secao
        mostrar_tela_musica(
            self.page,
            secao,
            self.faixas,
            self.favoritos,
            self.perfil,
            str(self.usuario.email or ""),
            str(self.usuario.id),
            self.file_picker,
            self.alternar_favorito,
            self.tocar,
            self.preparar_upload,
            self.excluir_faixa,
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

    async def alternar_favorito(self, musica: dict):
        if self.usuario is None:
            self.mensagem("Entre na sua conta para favoritar músicas.", erro=True)
            return
        musica_id = musica["id"]
        atual = musica_id in self.favoritos
        try:
            self.repositorio.alternar_favorito(musica_id, atual)
            if atual:
                self.favoritos.remove(musica_id)
            else:
                self.favoritos.add(musica_id)
            self.mostrar(self.secao)
        except Exception:
            logging.exception("Falha ao atualizar favorito.")
            self.mensagem("Não foi possível atualizar o favorito. Tente novamente.", erro=True)

    async def tocar(self, musica: dict):
        try:
            if self.secao == "favoritos":
                sequencia = [
                    faixa for faixa in self.faixas if faixa["id"] in self.favoritos
                ]
            elif self.secao == "perfil":
                sequencia = [
                    faixa
                    for faixa in self.faixas
                    if str(faixa.get("user_id")) == str(self.usuario.id)
                ]
            else:
                sequencia = list(self.faixas)
            self.fila = sequencia or [musica]
            self.indice_faixa = next(
                (
                    indice
                    for indice, faixa in enumerate(self.fila)
                    if faixa["id"] == musica["id"]
                ),
                -1,
            )
            if self.indice_faixa == -1:
                self.fila = [musica]
                self.indice_faixa = 0
            await self._tocar_indice(self.indice_faixa)
        except Exception:
            logging.exception("Falha ao reproduzir faixa.")
            self.mensagem("Não foi possível reproduzir esta música.", erro=True)

    async def _tocar_indice(self, indice: int):
        self.indice_faixa = indice
        self.faixa_atual = self.fila[indice]
        self.posicao_ms = 0
        self.duracao_ms = 0
        self.tocando = True
        if self.audio.src:
            try:
                await self.audio.pause()
            except Exception:
                pass
        self.audio.autoplay = True
        self.audio.src = self.fila[indice]["audio_url"]
        self.reproducao_pendente = True
        self.page.update()
        import asyncio

        await asyncio.sleep(0.25)
        await self._iniciar_reproducao()
        self.mostrar(self.secao)

    async def _audio_carregado(self, evento=None):
        if self.reproducao_pendente:
            await self._iniciar_reproducao()

    async def _iniciar_reproducao(self):
        import asyncio
        if not self.audio.src:
            return
        try:
            await asyncio.wait_for(self.audio.play(position=0), timeout=3)
        except TypeError:
            try:
                await asyncio.wait_for(self.audio.play(), timeout=3)
            except Exception:
                logging.exception("O cliente não respondeu ao comando play.")
        except Exception:
            logging.exception("O cliente não respondeu ao comando play.")
        finally:
            self.reproducao_pendente = False

    async def _estado_audio_alterado(self, evento: fta.AudioStateChangeEvent):
        self.tocando = evento.state == AudioState.PLAYING
        if evento.state == AudioState.COMPLETED:
            proximo = self.indice_faixa + 1
            if proximo < len(self.fila):
                try:
                    await self._tocar_indice(proximo)
                except Exception:
                    logging.exception("Falha ao avançar para a próxima faixa.")
                    self.mensagem("Não foi possível continuar a sequência.", erro=True)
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
        self.audio.autoplay = True
        self.reproducao_pendente = True
        self.page.update()
        await asyncio.sleep(0.15)
        await self._iniciar_reproducao()
        self.tocando = True
        self.mostrar(self.secao)

    async def buscar_posicao(self, milissegundos: int):
        await self.audio.seek(milissegundos)
        self.posicao_ms = milissegundos
        self.mostrar(self.secao)

    async def faixa_anterior(self):
        if not self.fila:
            return
        indice = max(0, self.indice_faixa - 1)
        await self._tocar_indice(indice)

    async def faixa_proxima(self):
        if not self.fila:
            return
        indice = min(len(self.fila) - 1, self.indice_faixa + 1)
        await self._tocar_indice(indice)

    async def preparar_upload(self, titulo: str, artista: str):
        if self.usuario is None:
            self.mensagem("Entre na sua conta para enviar músicas.", erro=True)
            return
        dados, erro = validar_metadados(titulo, artista)
        if erro:
            self.mensagem(erro, erro=True)
            return
        self.dados_upload = (dados["titulo"], dados["artista"])
        try:
            arquivos = await self.file_picker.pick_files(
                allow_multiple=False,
                allowed_extensions=["mp3"],
                with_data=True,
            )
        except Exception:
            logging.exception("Falha ao abrir o seletor de arquivos.")
            self.mensagem("Não foi possível abrir o seletor de arquivos.", erro=True)
            return
        if arquivos:
            await self._processar_arquivo(arquivos[0])

    async def _processar_arquivo(self, arquivo: ft.FilePickerFile):
        try:
            conteudo = arquivo.bytes
            if conteudo is None and arquivo.path:
                conteudo = Path(arquivo.path).read_bytes()
        except OSError:
            logging.exception("Falha ao ler o arquivo MP3 selecionado.")
            self.mensagem("Não foi possível ler o arquivo selecionado.", erro=True)
            return
        nome, erro = validar_arquivo_mp3(arquivo.name, conteudo or b"")
        if erro:
            self.mensagem(erro, erro=True)
            return
        titulo, artista = self.dados_upload
        try:
            self.repositorio.enviar_faixa(titulo, artista, nome, conteudo)
            self.carregar()
            self.mostrar("feed")
            self.mensagem("Música enviada para a comunidade!")
        except Exception:
            logging.exception("Falha ao enviar música.")
            self.mensagem("Não foi possível enviar a música. Verifique sua conexão e tente novamente.", erro=True)

    async def excluir_faixa(self, musica: dict):
        if self.usuario is None or str(musica.get("user_id")) != str(self.usuario.id):
            self.mensagem("Você só pode excluir músicas enviadas pela sua conta.", erro=True)
            return
        try:
            self.repositorio.excluir_faixa(musica)
            self.carregar()
            self.mostrar("perfil")
            self.mensagem("Música removida.")
        except Exception:
            logging.exception("Falha ao excluir música.")
            self.mensagem("Não foi possível remover a música. Tente novamente.", erro=True)

    async def sair(self):
        self.fila = []
        self.indice_faixa = -1
        try:
            if self.audio.src:
                await self.audio.pause()
        except Exception:
            logging.exception("Falha ao pausar a faixa ao sair.")
            self.mensagem("A música pode continuar tocando até a página ser fechada.", erro=True)
        self.usuario = None
        await self._sair_autenticacao()

    async def _sair_autenticacao(self):
        try:
            self.cliente.auth.sign_out()
            self.page.clean()
            from controllers.controle_autenticacao import ControleAutenticacao

            ControleAutenticacao(self.page, self.cliente, self.abrir).mostrar_login()
        except Exception:
            logging.exception("Falha ao encerrar a sessão.")
            self.mensagem("Não foi possível encerrar a sessão. Tente novamente.", erro=True)

    async def alterar_nome(self, novo_nome: str):
        nome = " ".join((novo_nome or "").split())
        if len(nome) < 3 or len(nome) > 80:
            self.mensagem("O nome deve ter entre 3 e 80 caracteres.", erro=True)
            return
        try:
            self.repositorio.atualizar_perfil(nome)
            self.perfil["nome"] = nome
            self.mensagem("Nome atualizado.")
            self.mostrar("perfil")
        except Exception:
            logging.exception("Falha ao alterar nome do perfil.")
            self.mensagem("Não foi possível alterar o nome.", erro=True)

    async def editar_faixa(self, musica: dict, novo_titulo: str):
        titulo = " ".join((novo_titulo or "").split())
        if len(titulo) < 2 or len(titulo) > 100:
            self.mensagem("O nome da música deve ter entre 2 e 100 caracteres.", erro=True)
            return
        if str(musica.get("user_id")) != str(self.usuario.id):
            self.mensagem("Você só pode editar músicas enviadas pela sua conta.", erro=True)
            return
        try:
            self.repositorio.editar_faixa(musica["id"], titulo)
            self.carregar()
            self.mostrar("perfil")
            self.mensagem("Nome da música atualizado.")
        except Exception:
            logging.exception("Falha ao editar música.")
            self.mensagem("Não foi possível editar a música.", erro=True)
