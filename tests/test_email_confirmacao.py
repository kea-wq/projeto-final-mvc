import os
import unittest
from unittest.mock import patch

from models.email_confirmacao import enviar_codigo_confirmacao


class TestEmailConfirmacao(unittest.TestCase):
    @patch("models.email_confirmacao.smtplib.SMTP_SSL")
    def test_envia_codigo_por_smtp(self, smtp):
        smtp.return_value.__enter__.return_value = smtp.return_value

        with patch.dict(os.environ, {
            "SMTP_EMAIL": "kaio@example.com",
            "SMTP_PASSWORD": "senha-de-teste",
            "SMTP_HOST": "smtp.gmail.com",
            "SMTP_PORT": "465",
        }):
            enviar_codigo_confirmacao("usuario@example.com", "123456")

        smtp.return_value.login.assert_called_once_with("kaio@example.com", "senha-de-teste")
        smtp.return_value.send_message.assert_called_once()


if __name__ == "__main__":
    unittest.main()
