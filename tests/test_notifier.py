from unittest.mock import patch, MagicMock
from monitor.notifications.telegram import notify


class TestNotifier:
    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_critical_format(self, mock_send):
        notify({"from": "sys@x.com", "subject": "Error critico"}, {"user": "admin@x.com"}, "critical")
        msg = mock_send.call_args[0][0]
        assert "ALERTA CRITICA" in msg or "ALERTA CRÍTICA" in msg
        assert "admin@x.com" in msg
        assert "sys@x.com" in msg
        assert "Error critico" in msg

    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_high_format(self, mock_send):
        notify({"from": "banco@x.com", "subject": "Pago recibido"}, {"user": "admin@x.com"}, "high")
        msg = mock_send.call_args[0][0]
        assert "PAGO DETECTADO" in msg

    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_client_format(self, mock_send):
        notify({"from": "cliente@x.com", "subject": "Consulta"}, {"user": "admin@x.com"}, "client")
        msg = mock_send.call_args[0][0]
        assert "CLIENTE INTERESADO" in msg or "CLIENTE" in msg

    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_bounce_format(self, mock_send):
        notify({"from": "mailer-daemon@x.com", "subject": "Undelivered"}, {"user": "admin@x.com"}, "bounce")
        msg = mock_send.call_args[0][0]
        assert "CORREO RECHAZADO" in msg

    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_normal_format(self, mock_send):
        notify({"from": "persona@x.com", "subject": "Hola"}, {"user": "admin@x.com"}, "normal")
        msg = mock_send.call_args[0][0]
        assert "Nuevo correo" in msg

    @patch("monitor.notifications.telegram.send_telegram_message", return_value=True)
    def test_all_fields_in_message(self, mock_send):
        notify(
            {"from": "remitente@x.com", "subject": "Asunto de prueba"},
            {"user": "cuenta@x.com"},
            "critical",
        )
        msg = mock_send.call_args[0][0]
        assert "cuenta@x.com" in msg
        assert "remitente@x.com" in msg
        assert "Asunto de prueba" in msg
