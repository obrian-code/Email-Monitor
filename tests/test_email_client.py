from unittest.mock import patch, MagicMock
import pytest
from monitor.email.client import EmailClient


@pytest.fixture
def client():
    return EmailClient("imap.test.com", 993, "user@test.com", "pass", timeout=10)


class TestEmailClient:
    def test_initialization(self):
        c = EmailClient("srv.com", 143, "u@p.com", "pwd", timeout=15)
        assert c.server == "srv.com"
        assert c.port == 143
        assert c.user == "u@p.com"
        assert c.password == "pwd"
        assert c.timeout == 15
        assert c.connection is None

    @patch("monitor.email.client.imaplib.IMAP4_SSL")
    def test_connect_success(self, mock_imap):
        mock_instance = MagicMock()
        mock_imap.return_value = mock_instance
        client = EmailClient("imap.test.com", 993, "u@t.com", "pass")
        client.connect()
        mock_imap.assert_called_once_with("imap.test.com", 993)
        mock_instance.login.assert_called_once_with("u@t.com", "pass")
        mock_instance.select.assert_called_once_with("inbox")
        assert client.connection is not None

    @patch("monitor.email.client.imaplib.IMAP4_SSL")
    def test_disconnect(self, mock_imap):
        mock_instance = MagicMock()
        mock_imap.return_value = mock_instance
        client = EmailClient("imap.test.com", 993, "u@t.com", "pass")
        client.connect()
        client.disconnect()
        mock_instance.close.assert_called_once()
        mock_instance.logout.assert_called_once()
        assert client.connection is None

    @patch("monitor.email.client.imaplib.IMAP4_SSL")
    def test_fetch_unseen_returns_emails(self, mock_imap):
        mock_instance = MagicMock()
        mock_instance.search.return_value = ("OK", [b"1 2"])
        mock_instance.fetch.side_effect = [
            ("OK", [(b"1", b"From: test@x.com\r\nSubject: Hola\r\nDate: Mon, 1 Jan 2024\r\n\r\nBody")]),
            ("OK", [(b"2", b"From: other@x.com\r\nSubject: Mundo\r\nDate: Mon, 1 Jan 2024\r\n\r\nBody")]),
        ]
        mock_imap.return_value = mock_instance

        client = EmailClient("imap.test.com", 993, "u@t.com", "pass")
        client.connection = mock_instance
        emails = client.fetch_unseen()
        assert len(emails) == 2
        assert emails[0]["from"] == "test@x.com"
        assert emails[0]["subject"] == "Hola"

    @patch("monitor.email.client.imaplib.IMAP4_SSL")
    def test_fetch_unseen_requires_connection(self, mock_imap):
        client = EmailClient("imap.test.com", 993, "u@t.com", "pass")
        with pytest.raises(RuntimeError, match="No conectado"):
            client.fetch_unseen()

    @patch("monitor.email.client.imaplib.IMAP4_SSL")
    def test_context_manager(self, mock_imap):
        mock_instance = MagicMock()
        mock_imap.return_value = mock_instance
        with EmailClient("imap.test.com", 993, "u@t.com", "pass") as c:
            assert c.connection is not None
        assert c.connection is None
