import unittest

from models.model_musica import validar_arquivo_mp3, validar_metadados
from models.model_usuario import validar_cadastro, validar_email


class TestValidacoes(unittest.TestCase):
    def test_cadastro_normaliza_nome_email_e_valida_senha_forte(self):
        dados, erro = validar_cadastro(
            "  Ana   Silva  ",
            " ANA@EXEMPLO.COM ",
            "Musica#2026abc",
            "Musica#2026abc",
        )
        self.assertEqual(erro, "")
        self.assertEqual(dados["nome"], "Ana Silva")
        self.assertEqual(dados["email"], "ana@exemplo.com")

    def test_senha_fraca_e_confirmacao_diferente_sao_rejeitadas(self):
        _, erro = validar_cadastro("Ana Silva", "ana@exemplo.com", "fraca", "outra")
        self.assertTrue(erro)

    def test_email_invalido_e_rejeitado(self):
        self.assertEqual(validar_email("nao-e-email"), "")

    def test_metadados_exigem_titulo_e_artista(self):
        _, erro = validar_metadados("x", "Artista")
        self.assertTrue(erro)

    def test_arquivo_exige_extensao_e_assinatura_mp3(self):
        _, erro = validar_arquivo_mp3("musica.mp3", b"texto comum")
        self.assertIn("não parece", erro)
        nome, erro = validar_arquivo_mp3("musica.mp3", b"ID3conteudo")
        self.assertEqual(erro, "")
        self.assertEqual(nome, "musica.mp3")


if __name__ == "__main__":
    unittest.main()
