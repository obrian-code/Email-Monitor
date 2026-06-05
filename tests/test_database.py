import os
import pytest
from monitor.core.database import init_db, get_session, Base
from monitor.database.repositories import account_repository, alert_repository


@pytest.fixture(autouse=True)
def _setup_db():
    from monitor.core.database import close_db
    init_db()
    yield
    session = get_session()
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    session.close()
    close_db()


class TestAccountRepository:
    def test_create_account(self):
        acc = account_repository.create("test@test.com", "pass123")
        assert acc["user"] == "test@test.com"
        assert acc["active"] is True
        assert acc["id"] > 0

    def test_get_account(self):
        created = account_repository.create("user@test.com", "secret")
        fetched = account_repository.get_by_id(created["id"])
        assert fetched is not None
        assert fetched["user"] == "user@test.com"

    def test_get_all_accounts(self):
        account_repository.create("a@test.com", "pass")
        account_repository.create("b@test.com", "pass")
        accounts = account_repository.get_all()
        assert len(accounts) >= 2

    def test_update_account(self):
        created = account_repository.create("old@test.com", "pass")
        updated = account_repository.update(created["id"], user="new@test.com")
        assert updated["user"] == "new@test.com"

    def test_delete_account(self):
        created = account_repository.create("del@test.com", "pass")
        account_repository.delete(created["id"])
        assert account_repository.get_by_id(created["id"]) is None

    def test_count_accounts(self):
        account_repository.create("c1@test.com", "pass")
        account_repository.create("c2@test.com", "pass")
        assert account_repository.count() >= 2

    def test_get_active_accounts(self):
        account_repository.create("act@test.com", "pass", active=True)
        account_repository.create("inact@test.com", "pass", active=False)
        active = account_repository.get_active()
        assert all(a["active"] for a in active)


class TestAlertRepository:
    def test_create_alert(self):
        alert = alert_repository.create("ERROR", "Test error", "test_account")
        assert alert["level"] == "ERROR"
        assert alert["message"] == "Test error"
        assert alert["account"] == "test_account"
        assert alert["resolved"] is False

    def test_get_alerts(self):
        alert_repository.create("INFO", "Info msg", "acc1")
        alert_repository.create("WARNING", "Warning msg", "acc2")
        alerts = alert_repository.get_all(limit=10)
        assert len(alerts) >= 2

    def test_get_alerts_unresolved_only(self):
        a1 = alert_repository.create("ERROR", "Err1", "acc")
        alert_repository.create("ERROR", "Err2", "acc")
        alert_repository.resolve(a1["id"])
        unresolved = alert_repository.get_all(limit=10, unresolved_only=True)
        assert all(not a["resolved"] for a in unresolved)

    def test_get_alerts_with_offset(self):
        for i in range(5):
            alert_repository.create("INFO", f"Msg {i}", "acc")
        page = alert_repository.get_all(limit=2, offset=0)
        assert len(page) == 2

    def test_resolve_alert(self):
        alert = alert_repository.create("ERROR", "Fix me", "acc")
        result = alert_repository.resolve(alert["id"], resolved_by="admin")
        assert result is True
        alerts = alert_repository.get_all(limit=10)
        resolved = next(a for a in alerts if a["id"] == alert["id"])
        assert resolved["resolved"] is True
        assert resolved.get("resolved_by") == "admin"

    def test_alert_count(self):
        alert_repository.create("INFO", "Count 1", "acc")
        alert_repository.create("WARNING", "Count 2", "acc")
        assert alert_repository.count() >= 2

    def test_alert_count_unresolved(self):
        a1 = alert_repository.create("ERROR", "Unres 1", "acc")
        alert_repository.create("ERROR", "Unres 2", "acc")
        alert_repository.resolve(a1["id"])
        assert alert_repository.count_unresolved() >= 1

    def test_backward_compatible_count(self):
        alert_repository.create("INFO", "BC", "acc")
        assert alert_repository.count() >= 1
        assert alert_repository.count(unresolved_only=False) >= 1
