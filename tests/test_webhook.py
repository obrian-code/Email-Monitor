from unittest.mock import patch, MagicMock
import pytest
from monitor.notifications.webhook import fire, notify_bounce, notify_alert, notify_email


class TestWebhook:
    @patch("monitor.notifications.webhook.fire")
    def test_notify_bounce(self, mock_fire):
        notify_bounce("acc@x.com", "sender@x.com", "Undelivered")
        mock_fire.assert_called_once_with(
            "bounce",
            {"account": "acc@x.com", "sender": "sender@x.com", "subject": "Undelivered"},
        )

    @patch("monitor.notifications.webhook.fire")
    def test_notify_alert(self, mock_fire):
        notify_alert("ERROR", "Server down", "acc@x.com")
        mock_fire.assert_called_once_with(
            "alert",
            {"level": "ERROR", "message": "Server down", "account": "acc@x.com"},
        )

    @patch("monitor.notifications.webhook.fire")
    def test_notify_email(self, mock_fire):
        notify_email("critical", "acc@x.com", "sender@x.com", "Urgent")
        mock_fire.assert_called_once_with(
            "email",
            {"category": "critical", "account": "acc@x.com", "sender": "sender@x.com", "subject": "Urgent"},
        )

    @patch("monitor.notifications.webhook.urlopen")
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://hook.example.com"])
    def test_fire_sends_post(self, mock_get_urls, mock_urlopen):
        fire("test", {"key": "value"})
        mock_urlopen.assert_called_once()
        req = mock_urlopen.call_args[0][0]
        assert req.method == "POST"
        assert req.has_header("Content-type")
        assert "test" in req.data.decode()

    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=[])
    def test_fire_no_urls(self, mock_get_urls):
        fire("test", {"key": "value"})

    @patch("monitor.notifications.webhook.urlopen", side_effect=Exception("Connection error"))
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://hook.example.com"])
    def test_fire_handles_error(self, mock_get_urls, mock_urlopen):
        fire("test", {"key": "value"})
        mock_urlopen.assert_called_once()

    @patch("monitor.notifications.webhook.urlopen")
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://h1.com", "https://h2.com"])
    def test_fire_multiple_urls(self, mock_get_urls, mock_urlopen):
        fire("test", {"key": "value"})
        assert mock_urlopen.call_count == 2

    @patch("monitor.notifications.webhook.urlopen")
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://hook.example.com"])
    def test_fire_headers(self, mock_get_urls, mock_urlopen):
        fire("test", {"key": "value"})
        req = mock_urlopen.call_args[0][0]
        assert req.has_header("User-agent")
        assert req.has_header("Content-type")


class TestGetWebhookUrls:
    @patch("monitor.database.repositories.setting_repository")
    def test_from_settings(self, mock_repo):
        mock_repo.get.return_value = "https://h1.com, https://h2.com"
        from monitor.notifications.webhook import _get_webhook_urls
        urls = _get_webhook_urls()
        assert urls == ["https://h1.com", "https://h2.com"]

    @patch("monitor.database.repositories.setting_repository")
    def test_empty_settings_fallback(self, mock_repo):
        mock_repo.get.return_value = ""
        from monitor.notifications.webhook import _get_webhook_urls
        urls = _get_webhook_urls()
        assert urls == []

    @patch("monitor.database.repositories.setting_repository")
    def test_settings_exception_fallback(self, mock_repo):
        mock_repo.get.side_effect = Exception("DB error")
        from monitor.notifications.webhook import _get_webhook_urls
        urls = _get_webhook_urls()
        assert urls == []


class TestWebhookIntegration:
    @patch("monitor.notifications.webhook.urlopen")
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://hook.example.com"])
    def test_bounce_sends_correct_payload(self, mock_get_urls, mock_urlopen):
        notify_bounce("acc@x.com", "sender@x.com", "Undelivered")
        req = mock_urlopen.call_args[0][0]
        import json
        payload = json.loads(req.data.decode())
        assert payload["event"] == "bounce"
        assert payload["data"]["account"] == "acc@x.com"

    @patch("monitor.notifications.webhook.urlopen")
    @patch("monitor.notifications.webhook._get_webhook_urls", return_value=["https://hook.example.com"])
    def test_email_sends_correct_payload(self, mock_get_urls, mock_urlopen):
        notify_email("high", "acc@x.com", "sender@x.com", "Payment")
        req = mock_urlopen.call_args[0][0]
        import json
        payload = json.loads(req.data.decode())
        assert payload["event"] == "email"
        assert payload["data"]["category"] == "high"
