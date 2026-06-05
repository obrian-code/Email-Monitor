import threading
import time
from monitor.services.monitor_service import EmailMonitorService


class TestMonitorService:
    def setup_method(self):
        EmailMonitorService._instance = None

    def _reset_singleton(self):
        EmailMonitorService._instance = None

    def test_singleton(self):
        s1 = EmailMonitorService()
        s2 = EmailMonitorService()
        assert s1 is s2

    def test_initial_state_not_running(self):
        svc = EmailMonitorService()
        assert svc.is_running() is False

    def test_get_state(self):
        svc = EmailMonitorService()
        state = svc.get_state()
        assert "running" in state
        assert "accounts" in state
        assert "stats" in state
        assert "logs" in state
        assert "notifications" in state
        assert state["running"] is False

    def test_push_log(self):
        svc = EmailMonitorService()
        svc.push_log("INFO", "Test log message")
        state = svc.get_state()
        logs = state.get("logs", [])
        assert len(logs) == 1
        assert logs[0]["level"] == "INFO"
        assert logs[0]["message"] == "Test log message"
        assert "time" in logs[0]

    def test_push_notification(self):
        svc = EmailMonitorService()
        svc.push_notification("critical", "test@x.com", "Test notification", "sent")
        state = svc.get_state()
        notifs = state.get("notifications", [])
        assert len(notifs) == 1
        assert notifs[0]["type"] == "critical"
        assert notifs[0]["account"] == "test@x.com"
        assert notifs[0]["message"] == "Test notification"
        assert notifs[0]["status"] == "sent"

    def test_push_notification_default_status(self):
        svc = EmailMonitorService()
        svc.push_notification("info", "acc", "msg")
        notifs = svc.get_state().get("notifications", [])
        assert notifs[0]["status"] == "sent"

    def test_logs_capped(self):
        svc = EmailMonitorService()
        for i in range(250):
            svc.push_log("DEBUG", f"Log {i}")
        state = svc.get_state()
        assert len(state["logs"]) <= svc.MAX_LOGS

    def test_get_status(self):
        svc = EmailMonitorService()
        status = svc.get_status()
        assert "running" in status
        assert "accounts" in status
