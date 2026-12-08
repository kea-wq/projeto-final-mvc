"""Interface do feed, favoritos, uploads e perfil."""

import flet as ft

FUNDO = "#101114"
PAINEL = "#1A1B20"
DESTAQUE = "#F76C3B"


def _cartao_faixa(page, faixa, favorita, proprietaria, ao_favoritar, tocar, excluir, editar=None):
    async def favoritar(_):
        await ao_favoritar(faixa)

    async def reproduzir(_):
        await tocar(faixa)

    botoes = [
        ft.IconButton(
            icon=ft.Icons.FAVORITE if favorita else ft.Icons.FAVORITE_BORDER,
            icon_color="#FF6B83" if favorita else "#A8A9B2",
            tooltip="Remover dos favoritos" if favorita else "Adicionar aos favoritos",
            on_click=favoritar,
        ),
        ft.IconButton(
            icon=ft.Icons.PLAY_CIRCLE_FILL,
            icon_color=DESTAQUE,
            icon_size=34,
            tooltip="Tocar",
            on_click=reproduzir,
        ),
    ]
    if proprietaria:
        if editar:
            async def confirmar_edicao(titulo_novo):
                page.pop_dialog()
                await editar(faixa, titulo_novo)

            def pedir_edicao(_):
                campo = ft.TextField(label="Nome da música", value=faixa["titulo"], max_length=100)

                async def salvar(_):
                    await confirmar_edicao(campo.value)

                page.show_dialog(
                    ft.AlertDialog(
                        modal=True,
                        title="Editar nome da música",
                        content=campo,
                        actions=[
                            ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()),
                            ft.TextButton("Salvar", on_click=salvar),
                        ],
                    )
                )

            botoes.append(
                ft.IconButton(
                    icon=ft.Icons.EDIT_OUTLINED,
                    icon_color="#A8A9B2",
                    tooltip="Editar nome da música",
                    on_click=pedir_edicao,
                )
            )

        async def confirmar_exclusao(_):
            page.pop_dialog()
            await excluir(faixa)

        def pedir_confirmacao(_):
            page.show_dialog(
                ft.AlertDialog(
                    modal=True,
                    title="Excluir música?",
                    content=ft.Text(f'"{faixa["titulo"]}" será removida da comunidade.'),
                    actions=[
                        ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()),
                        ft.TextButton("Excluir", on_click=confirmar_exclusao),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
            )

        botoes.append(
            ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_color="#A8A9B2",
                tooltip="Excluir faixa",
                on_click=pedir_confirmacao,
            )
        )
    return ft.Container(
        expand=True,
        padding=16,
        border_radius=16,
        bgcolor=PAINEL,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    expand=True,
                    spacing=14,
                    controls=[
                        ft.Container(
                            width=48,
                            height=48,
                            alignment=ft.Alignment.CENTER,
                            border_radius=12,
                            bgcolor="#30241F",
                            content=ft.Icon(ft.Icons.ALBUM, color=DESTAQUE),
                        ),
                        ft.Column(
                            expand=True,
                            spacing=4,
                            controls=[
                                ft.Text(faixa["titulo"], weight=ft.FontWeight.BOLD, size=16, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(faixa["artista"], size=13, color="#A8A9B2", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ],
                        ),
                    ],
                ),
                ft.Row(spacing=0, controls=botoes),
            ],
        ),
    )


def mostrar_tela_musica(
    page,
    secao,
    faixas,
    favoritos,
    perfil,
    email,
    usuario_id,
    file_picker,
    ao_favoritar,
    tocar,
    preparar_upload,
    excluir,
    navegar,
    sair,
    modo_demo=False,
    alterar_nome=None,
    editar_musica=None,
    faixa_atual=None,
    posicao_ms=0,
    duracao_ms=0,
    tocando=False,
    pausar=None,
    retomar=None,
    buscar_posicao=None,
    faixa_anterior=None,
    faixa_proxima=None,
):
    page.clean()
    page.bgcolor = FUNDO
    page.padding = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.vertical_alignment = ft.MainAxisAlignment.START

    def botao_nav(rotulo, destino, icone):
        return ft.TextButton(
            content=rotulo,
            icon=icone,
            on_click=lambda _: navegar(destino),
            style=ft.ButtonStyle(color=DESTAQUE if secao == destino else "#A8A9B2"),
        )

    page.appbar = ft.AppBar(
        bgcolor=FUNDO,
        leading=ft.Icon(ft.Icons.MUSIC_NOTE, color=DESTAQUE),
        title=ft.Text("Kaio", weight=ft.FontWeight.BOLD),
        actions=[
            botao_nav("Explorar", "feed", ft.Icons.EXPLORE),
            botao_nav("Favoritos", "favoritos", ft.Icons.FAVORITE_BORDER),
            botao_nav("Perfil", "perfil", ft.Icons.PERSON_OUTLINE),
            ft.IconButton(icon=ft.Icons.LOGOUT, tooltip="Sair", on_click=sair),
        ],
    )

    titulo = {
        "feed": "Explore sons novos",
        "favoritos": "Suas faixas favoritas",
        "perfil": "Seu perfil",
    }.get(secao, "Explore sons novos")

    nome = perfil.get("nome") or getattr(page, "data", None) or "Ouvinte"
    if secao == "perfil":
        nome_campo = ft.TextField(label="Nome completo", value=nome, max_length=80)

        async def salvar_nome(_):
            if alterar_nome:
                await alterar_nome(nome_campo.value)

        conteudo = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(expand=True, spacing=4, controls=[
                        ft.Text(nome, size=24, weight=ft.FontWeight.BOLD),
                        ft.Text(email, color="#A8A9B2"),
                    ]),
                    ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Alterar nome", on_click=lambda _: page.show_dialog(ft.AlertDialog(modal=True, title="Alterar nome completo", content=nome_campo, actions=[ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()), ft.TextButton("Salvar", on_click=salvar_nome)]))),
                ],
            ),
            ft.Divider(color="#303137"),
            ft.Text("Músicas enviadas por você", size=18, weight=ft.FontWeight.BOLD),
        ]
        faixas_visiveis = [faixa for faixa in faixas if str(faixa.get("user_id")) == str(usuario_id)]
    else:
        conteudo = []
        faixas_visiveis = (
            [faixa for faixa in faixas if faixa["id"] in favoritos]
            if secao == "favoritos"
            else list(faixas)
        )

    if secao == "feed":
        titulo_musica = ft.TextField(label="Nome da música", max_length=100, expand=True)
        artista = ft.TextField(label="Artista", max_length=80, expand=True)

        async def selecionar_arquivo(_):
            await preparar_upload(titulo_musica.value, artista.value)

        conteudo.extend([
            ft.Container(
                padding=18,
                border_radius=16,
                bgcolor=PAINEL,
                content=ft.Column(spacing=12, controls=[
                    ft.Text("Compartilhe uma faixa MP3", size=18, weight=ft.FontWeight.BOLD),
                    ft.Row(controls=[titulo_musica, artista]),
                    ft.Button(content="Escolher MP3 e enviar", icon=ft.Icons.UPLOAD_FILE, on_click=selecionar_arquivo, bgcolor=DESTAQUE, color="#111111"),
                    ft.Text("Até 15 MB. O arquivo ficará disponível para todos.", size=12, color="#A8A9B2"),
                ]),
            ),
            ft.Container(height=4),
        ])

    busca = ft.TextField(
        label="Pesquisar por música ou artista",
        prefix_icon=ft.Icons.SEARCH,
        expand=True,
    )
    busca_container = ft.Container(
        expand=True,
        content=busca,
    )
    lista = ft.Column(
        expand=True,
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def atualizar_lista(_=None):
        termo = (busca.value or "").strip().lower()
        encontradas = [
            faixa for faixa in faixas_visiveis
            if termo in str(faixa.get("titulo", "")).lower()
            or termo in str(faixa.get("artista", "")).lower()
        ]
        lista.controls = [
            _cartao_faixa(
                page,
                faixa,
                faixa["id"] in favoritos,
                secao == "perfil" and str(faixa.get("user_id")) == str(usuario_id),
                ao_favoritar,
                tocar,
                excluir,
                editar_musica,
            )
            for faixa in encontradas
        ]
        if not encontradas:
            lista.controls = [ft.Text("Nenhuma música encontrada.", color="#A8A9B2", text_align=ft.TextAlign.CENTER)]
        page.update()

    busca.on_change = atualizar_lista
    conteudo.append(busca_container)

    atualizar_lista()
    conteudo.append(lista)

    def formatar_tempo(milissegundos: int) -> str:
        segundos = max(0, int(milissegundos // 1000))
        minutos, segundos = divmod(segundos, 60)
        return f"{minutos}:{segundos:02d}"

    player = ft.Container()
    if faixa_atual:
        posicao = max(0, min(posicao_ms, duracao_ms or posicao_ms))

        async def alternar_reproducao(_):
            if tocando and pausar:
                await pausar()
            elif retomar:
                await retomar()

        async def mover(event):
            if buscar_posicao:
                await buscar_posicao(int(event.control.value))

        async def tocar_anterior(_):
            if faixa_anterior:
                await faixa_anterior()

        async def tocar_proxima(_):
            if faixa_proxima:
                await faixa_proxima()

        player = ft.Container(
            padding=12,
            bgcolor="#1A1B20",
            border=ft.Border.only(top=ft.BorderSide(1, "#303137")),
            content=ft.Column(tight=True, spacing=4, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    ft.Column(expand=True, tight=True, spacing=2, controls=[
                        ft.Text(faixa_atual["titulo"], weight=ft.FontWeight.BOLD, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(faixa_atual["artista"], size=12, color="#A8A9B2", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ]),
                    ft.Row(spacing=4, controls=[
                        ft.IconButton(icon=ft.Icons.SKIP_PREVIOUS, icon_color="#E3E4EA", tooltip="Faixa anterior", on_click=tocar_anterior),
                        ft.IconButton(icon=ft.Icons.PAUSE if tocando else ft.Icons.PLAY_ARROW, icon_color=DESTAQUE, tooltip="Pausar" if tocando else "Continuar", on_click=alternar_reproducao),
                        ft.IconButton(icon=ft.Icons.SKIP_NEXT, icon_color="#E3E4EA", tooltip="Próxima faixa", on_click=tocar_proxima),
                    ]),
                ]),
                ft.Row(spacing=8, controls=[
                    ft.Text(formatar_tempo(posicao), size=11, color="#A8A9B2"),
                    ft.Slider(value=float(posicao), min=0, max=float(duracao_ms or posicao or 1), divisions=max(1, int((duracao_ms or posicao or 1000) / 1000)), on_change=mover, expand=True),
                    ft.Text(formatar_tempo(duracao_ms), size=11, color="#A8A9B2"),
                ]),
            ]),
        )

    area_principal = ft.Container(
        expand=True,
        padding=24,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(expand=True, spacing=14, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(titulo, size=28, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
            ft.Text("Descubra a próxima música que vai ficar na sua cabeça.", color="#A8A9B2") if secao == "feed" else ft.Container(),
            ft.Text("Modo demonstração: dados fictícios; alterações não serão salvas.", size=12, color="#F6C177") if modo_demo else ft.Container(),
            *conteudo,
        ]),
    )

    page.add(
        ft.Column(
            expand=True,
            spacing=0,
            controls=[area_principal, player],
        )
    )
