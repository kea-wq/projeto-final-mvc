"""Autenticação e armazenamento locais reais para o aplicativo Kaio."""

import hashlib
import secrets
import sqlite3
import uuid
from pathlib import Path


class BancoLocal:
    def __init__(self, diretorio: str | None = None):
        raiz = Path(diretorio or Path(__file__).resolve().parents[1] / "dados")
        raiz.mkdir(parents=True, exist_ok=True)
        self.pasta_musicas = raiz / "musicas"
        self.pasta_musicas.mkdir(parents=True, exist_ok=True)
        self.caminho = raiz / "kaio.db"
        self._inicializar()

    def _conectar(self):
        banco = sqlite3.connect(self.caminho)
        banco.row_factory = sqlite3.Row
        banco.execute("PRAGMA foreign_keys = ON")
        return banco

    def _inicializar(self):
        with self._conectar() as banco:
            banco.executescript("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id TEXT PRIMARY KEY,
                    nome TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    salt TEXT NOT NULL,
                    senha_hash TEXT NOT NULL,
                    confirmado INTEGER NOT NULL DEFAULT 0,
                    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS musicas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    titulo TEXT NOT NULL,
                    artista TEXT NOT NULL,
                    nome_arquivo TEXT NOT NULL,
                    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES usuarios(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS favoritos (
                    user_id TEXT NOT NULL,
                    musica_id INTEGER NOT NULL,
                    PRIMARY KEY(user_id, musica_id),
                    FOREIGN KEY(user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                    FOREIGN KEY(musica_id) REFERENCES musicas(id) ON DELETE CASCADE
                );
            """)

    @staticmethod
    def _hash(senha: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", senha.encode(), salt.encode(), 260_000).hex()

    def cadastrar(self, nome: str, email: str, senha: str):
        email = email.strip().lower()
        salt = secrets.token_hex(16)
        usuario_id = str(uuid.uuid4())
        with self._conectar() as banco:
            try:
                banco.execute(
                    "INSERT INTO usuarios(id,nome,email,salt,senha_hash,confirmado) VALUES(?,?,?,?,?,1)",
                    (usuario_id, nome.strip(), email, salt, self._hash(senha, salt)),
                )
            except sqlite3.IntegrityError:
                return None, "Este e-mail já possui uma conta.", ""
        return usuario_id, "Conta criada.", ""

    def entrar(self, email: str, senha: str):
        with self._conectar() as banco:
            usuario = banco.execute(
                "SELECT * FROM usuarios WHERE lower(email)=?", (email.strip().lower(),)
            ).fetchone()
        if not usuario:
            return None, "E-mail ou senha inválidos.", None
        if self._hash(senha, usuario["salt"]) != usuario["senha_hash"]:
            return None, "E-mail ou senha inválidos.", None
        return usuario, "", None

    def listar_musicas(self):
        with self._conectar() as banco:
            linhas = banco.execute("""
                SELECT m.*, u.nome AS nome_usuario
                FROM musicas m JOIN usuarios u ON u.id=m.user_id
                ORDER BY m.criado_em DESC
            """).fetchall()
        return [dict(linha) for linha in linhas]

    def listar_favoritos(self, usuario_id: str):
        with self._conectar() as banco:
            linhas = banco.execute(
                "SELECT musica_id FROM favoritos WHERE user_id=?", (usuario_id,)
            ).fetchall()
        return {linha["musica_id"] for linha in linhas}

    def alternar_favorito(self, usuario_id: str, musica_id: int):
        with self._conectar() as banco:
            existente = banco.execute(
                "SELECT 1 FROM favoritos WHERE user_id=? AND musica_id=?",
                (usuario_id, musica_id),
            ).fetchone()
            if existente:
                banco.execute("DELETE FROM favoritos WHERE user_id=? AND musica_id=?", (usuario_id, musica_id))
            else:
                banco.execute("INSERT INTO favoritos(user_id,musica_id) VALUES(?,?)", (usuario_id, musica_id))

    def enviar_musica(self, usuario_id: str, titulo: str, artista: str, nome: str, conteudo: bytes):
        nome_seguro = f"{uuid.uuid4().hex}-{nome}"
        destino = self.pasta_musicas / nome_seguro
        destino.write_bytes(conteudo)
        try:
            with self._conectar() as banco:
                cursor = banco.execute(
                    "INSERT INTO musicas(user_id,titulo,artista,nome_arquivo) VALUES(?,?,?,?)",
                    (usuario_id, titulo, artista, nome_seguro),
                )
                return cursor.lastrowid
        except Exception:
            destino.unlink(missing_ok=True)
            raise

    def excluir_musica(self, usuario_id: str, musica_id: int):
        with self._conectar() as banco:
            musica = banco.execute(
                "SELECT * FROM musicas WHERE id=? AND user_id=?", (musica_id, usuario_id)
            ).fetchone()
            if not musica:
                raise PermissionError("Você só pode excluir suas próprias músicas.")
            banco.execute("DELETE FROM musicas WHERE id=?", (musica_id,))
        (self.pasta_musicas / musica["nome_arquivo"]).unlink(missing_ok=True)

    def atualizar_nome_usuario(self, usuario_id: str, nome: str):
        with self._conectar() as banco:
            banco.execute("UPDATE usuarios SET nome=? WHERE id=?", (nome, usuario_id))

    def editar_musica(self, usuario_id: str, musica_id: int, titulo: str):
        with self._conectar() as banco:
            musica = banco.execute(
                "SELECT * FROM musicas WHERE id=? AND user_id=?", (musica_id, usuario_id)
            ).fetchone()
            if not musica:
                raise PermissionError("Você só pode editar suas próprias músicas.")
            banco.execute("UPDATE musicas SET titulo=? WHERE id=?", (titulo, musica_id))

    def caminho_musica(self, nome_arquivo: str):
        return str(self.pasta_musicas / nome_arquivo)
