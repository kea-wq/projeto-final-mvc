"""Acesso às faixas públicas, uploads e favoritos no Supabase."""

from uuid import uuid4


class RepositorioMusica:
    BUCKET = "musicas"

    def __init__(self, cliente, usuario_id: str):
        self.cliente = cliente
        self.usuario_id = usuario_id

    def listar_faixas(self):
        resposta = (
            self.cliente.table("musicas")
            .select("id,user_id,titulo,artista,storage_path,criado_em")
            .order("criado_em", desc=True)
            .execute()
        )
        faixas = resposta.data or []
        bucket = self.cliente.storage.from_(self.BUCKET)
        for faixa in faixas:
            faixa["audio_url"] = bucket.get_public_url(faixa["storage_path"])
        return faixas

    def listar_favoritos(self):
        resposta = (
            self.cliente.table("favoritos")
            .select("musica_id")
            .eq("user_id", self.usuario_id)
            .execute()
        )
        return {linha["musica_id"] for linha in resposta.data or []}

    def listar_perfil(self):
        resposta = (
            self.cliente.table("perfis")
            .select("nome")
            .eq("user_id", self.usuario_id)
            .maybe_single()
            .execute()
        )
        return resposta.data or {}

    def alternar_favorito(self, musica_id: int, esta_favoritada: bool):
        consulta = self.cliente.table("favoritos")
        if esta_favoritada:
            return (
                consulta.delete()
                .eq("musica_id", musica_id)
                .eq("user_id", self.usuario_id)
                .execute()
            )
        return consulta.insert(
            {"user_id": self.usuario_id, "musica_id": musica_id}
        ).execute()

    def enviar_faixa(self, titulo: str, artista: str, nome_arquivo: str, conteudo: bytes):
        caminho = f"{self.usuario_id}/{uuid4().hex}-{nome_arquivo}"
        self.cliente.storage.from_(self.BUCKET).upload(
            caminho,
            conteudo,
            {"content-type": "audio/mpeg", "upsert": "false"},
        )
        try:
            resposta = (
                self.cliente.table("musicas")
                .insert(
                    {
                        "user_id": self.usuario_id,
                        "titulo": titulo,
                        "artista": artista,
                        "storage_path": caminho,
                    }
                )
                .execute()
            )
            return resposta.data[0] if resposta.data else None
        except Exception:
            self.cliente.storage.from_(self.BUCKET).remove([caminho])
            raise

    def excluir_faixa(self, musica: dict):
        (
            self.cliente.table("musicas")
            .delete()
            .eq("id", musica["id"])
            .eq("user_id", self.usuario_id)
            .execute()
        )
        self.cliente.storage.from_(self.BUCKET).remove([musica["storage_path"]])

    def atualizar_perfil(self, nome: str):
        return (
            self.cliente.table("perfis")
            .update({"nome": nome})
            .eq("user_id", self.usuario_id)
            .execute()
        )

    def editar_faixa(self, musica_id: int, titulo: str):
        return (
            self.cliente.table("musicas")
            .update({"titulo": titulo})
            .eq("id", musica_id)
            .eq("user_id", self.usuario_id)
            .execute()
        )
