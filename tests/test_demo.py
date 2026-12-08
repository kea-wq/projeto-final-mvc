import unittest
from unittest.mock import patch

import main


class PaginaFalsa:
    def __init__(self):
        self.overlay = []
        self.controls = []
        self.query = {}

    def clean(self):
        self.controls.clear()

    def add(self, *controls):
        self.controls.extend(controls)

    def update(self):
        pass


class TestInicializacaoSupabase(unittest.TestCase):
    def test_main_usa_autenticacao_real(self):
        page = PaginaFalsa()
        cliente = object()
        with patch.object(main, "conectar_supabase", return_value=cliente), patch.object(
            main, "ControleMusica"
        ), patch.object(main, "ControleAutenticacao") as controle:
            main.main(page)

        controle.assert_called_once()
        controle.return_value.mostrar_login.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
