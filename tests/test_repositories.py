import os
from datetime import datetime, timedelta
import pytest
from monitor.core.database import init_db, get_session, Base
from monitor.database.repositories import (
    account_repository, alert_repository, email_repository,
    bounce_repository, user_repository, filter_repository,
    audit_repository, setting_repository, health_repository,
)


@pytest.fixture(autouse=True)
def _setup_db():
    from monitor.core.database import close_db
    init_db()
    session = get_session()
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    yield
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    session.close()
    close_db()


@pytest.fixture
def db_session():
    return get_session()


class TestEmailRepository:
    def test_save_and_get_by_id(self):
        acc = account_repository.create("test@test.com", "pass")
        email = email_repository.save(
            uid="uid1", account_id=acc["id"],
            sender="sender@x.com", subject="Test",
            category="critical", body="Hello world",
        )
        assert email["id"] > 0
        assert email["uid"] == "uid1"
        assert email["sender"] == "sender@x.com"
        assert email["category"] == "critical"

        fetched = email_repository.get_by_id(email["id"])
        assert fetched is not None
        assert fetched["subject"] == "Test"

    def test_get_by_uid(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("uid-x", acc["id"], "x@x.com", "Subj")
        found = email_repository.get_by_uid("uid-x", acc["id"])
        assert found is not None
        assert found["subject"] == "Subj"

    def test_get_by_uid_wrong_account(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("uid-y", acc["id"], "x@x.com", "Subj")
        found = email_repository.get_by_uid("uid-y", 9999)
        assert found is None

    def test_get_by_id_nonexistent(self):
        assert email_repository.get_by_id(99999) is None

    def test_exists(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("uid-exists", acc["id"], "x@x.com", "Subj")
        assert email_repository.exists("uid-exists", acc["id"]) is True
        assert email_repository.exists("no-exist", acc["id"]) is False

    def test_get_all_with_filters(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("e1", acc["id"], "a@x.com", "Urgent", category="critical")
        email_repository.save("e2", acc["id"], "b@x.com", "Normal", category="normal")
        email_repository.save("e3", acc["id"], "c@x.com", "Urgent issue", category="critical")

        criticals = email_repository.get_all(category="critical")
        assert len(criticals) == 2

        searched = email_repository.get_all(search="Normal")
        assert len(searched) == 1
        assert searched[0]["subject"] == "Normal"

    def test_get_all_with_date_filters(self):
        acc = account_repository.create("a@test.com", "p")
        now = datetime.utcnow()
        yesterday = now - timedelta(days=1)
        email_repository.save("d1", acc["id"], "x@x.com", "Today", received_at=now)
        email_repository.save("d2", acc["id"], "x@x.com", "Yesterday", received_at=yesterday)

        today_str = now.strftime("%Y-%m-%d")
        results = email_repository.get_all(date_from=today_str)
        assert len(results) >= 1

    def test_get_all_with_limit_and_offset(self):
        acc = account_repository.create("a@test.com", "p")
        for i in range(10):
            email_repository.save(f"uid{i}", acc["id"], "x@x.com", f"Email {i}")
        page = email_repository.get_all(limit=3, offset=0)
        assert len(page) == 3

    def test_count(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("c1", acc["id"], "x@x.com", "A", category="critical")
        email_repository.save("c2", acc["id"], "x@x.com", "B", category="normal")
        assert email_repository.count() == 2
        assert email_repository.count(category="critical") == 1

    def test_count_with_date_filters(self):
        acc = account_repository.create("a@test.com", "p")
        now = datetime.utcnow()
        email_repository.save("dc1", acc["id"], "x@x.com", "Now", received_at=now)
        today_str = now.strftime("%Y-%m-%d")
        assert email_repository.count(date_from=today_str) >= 1
        yesterday = now - timedelta(days=2)
        tomorrow = now + timedelta(days=1)
        assert email_repository.count(date_from=yesterday.strftime("%Y-%m-%d"), date_to=tomorrow.strftime("%Y-%m-%d")) >= 1

    def test_get_daily_counts(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("dc1", acc["id"], "x@x.com", "A", received_at=datetime.utcnow())
        counts = email_repository.get_daily_counts(days=7)
        assert isinstance(counts, list)

    def test_get_categories_count(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("cc1", acc["id"], "x@x.com", "A", category="critical")
        email_repository.save("cc2", acc["id"], "x@x.com", "B", category="normal")
        cats = email_repository.get_categories_count()
        assert cats.get("critical", 0) >= 1
        assert cats.get("normal", 0) >= 1

    def test_get_today_count(self):
        acc = account_repository.create("a@test.com", "p")
        email_repository.save("tc1", acc["id"], "x@x.com", "A", received_at=datetime.utcnow())
        assert email_repository.get_today_count() >= 1

    def test_get_top_accounts(self):
        acc = account_repository.create("top@test.com", "p")
        email_repository.save("ta1", acc["id"], "x@x.com", "A", received_at=datetime.utcnow())
        email_repository.save("ta2", acc["id"], "x@x.com", "B", received_at=datetime.utcnow())
        tops = email_repository.get_top_accounts(limit=5)
        assert len(tops) >= 1
        assert tops[0]["account_id"] == acc["id"]
        assert tops[0]["total"] >= 2

    def test_body_truncation(self):
        acc = account_repository.create("body@test.com", "p")
        long_body = "X" * 500
        email = email_repository.save("body1", acc["id"], "x@x.com", "Body test", body=long_body)
        assert len(email["body"]) <= 203
        assert email["body"].endswith("...")

    def test_body_empty(self):
        acc = account_repository.create("body2@test.com", "p")
        email = email_repository.save("body2", acc["id"], "x@x.com", "No body")
        assert email["body"] == ""


class TestBounceRepository:
    def test_save_and_get_all(self):
        acc = account_repository.create("test@test.com", "pass")
        bounce = bounce_repository.save(
            uid="b1", account_id=acc["id"],
            sender="mailer-daemon@x.com", recipient="admin@x.com",
            subject="Undelivered", bounce_type="hard", reason="User unknown",
        )
        assert bounce["id"] > 0
        assert bounce["sender"] == "mailer-daemon@x.com"
        assert bounce["bounce_type"] == "hard"

        bounces = bounce_repository.get_all()
        assert len(bounces) == 1

    def test_get_all_with_search(self):
        acc = account_repository.create("test@test.com", "pass")
        bounce_repository.save("b2", acc["id"], "mailer@x.com", "admin@x.com", "Undelivered")
        bounce_repository.save("b3", acc["id"], "other@x.com", "admin@x.com", "Invoice")
        results = bounce_repository.get_all(search="Undelivered")
        assert len(results) == 1
        results2 = bounce_repository.get_all(search="admin")
        assert len(results2) == 2

    def test_get_all_with_offset_and_limit(self):
        acc = account_repository.create("test@test.com", "pass")
        for i in range(5):
            bounce_repository.save(f"b{i}", acc["id"], f"m{i}@x.com", "admin@x.com", f"Subj {i}")
        page = bounce_repository.get_all(limit=2, offset=0)
        assert len(page) == 2

    def test_count(self):
        acc = account_repository.create("test@test.com", "pass")
        bounce_repository.save("bc1", acc["id"], "m@x.com", "admin@x.com", "Subj")
        bounce_repository.save("bc2", acc["id"], "m2@x.com", "admin@x.com", "Subj2")
        assert bounce_repository.count() == 2

    def test_count_with_search(self):
        acc = account_repository.create("test@test.com", "pass")
        bounce_repository.save("bcs1", acc["id"], "m@x.com", "admin@x.com", "Delivery failed")
        bounce_repository.save("bcs2", acc["id"], "m2@x.com", "admin@x.com", "Normal subj")
        assert bounce_repository.count(search="Delivery") == 1
        assert bounce_repository.count(search="admin") == 2

    def test_count_no_search(self):
        acc = account_repository.create("test@test.com", "pass")
        bounce_repository.save("bcn1", acc["id"], "m@x.com", "admin@x.com", "Subj")
        assert bounce_repository.count(search=None) >= 1


class TestUserRepository:
    def test_create_and_get_by_username(self):
        user = user_repository.create("agente", "hash123", role="operator")
        assert user["username"] == "agente"
        assert user["role"] == "operator"

        fetched = user_repository.get_by_username("agente")
        assert fetched is not None
        assert fetched["username"] == "agente"

    def test_get_by_username_not_found(self):
        assert user_repository.get_by_username("no_existe") is None

    def test_get_by_id(self):
        user = user_repository.create("getbyid", "hash", role="readonly")
        fetched = user_repository.get_by_id(user["id"])
        assert fetched["username"] == "getbyid"

    def test_get_by_id_not_found(self):
        assert user_repository.get_by_id(99999) is None

    def test_authenticate_success(self):
        from werkzeug.security import generate_password_hash
        user_repository.create("logmein", generate_password_hash("secret123"), role="admin")
        result = user_repository.authenticate("logmein", "secret123")
        assert result is not None
        assert result["role"] == "admin"

    def test_authenticate_wrong_password(self):
        from werkzeug.security import generate_password_hash
        user_repository.create("wrongpwd", generate_password_hash("correct"), role="admin")
        result = user_repository.authenticate("wrongpwd", "wrong")
        assert result is None

    def test_authenticate_unknown_user(self):
        result = user_repository.authenticate("unknown", "pass")
        assert result is None

    def test_get_all(self):
        user_repository.create("u1", "h1")
        user_repository.create("u2", "h2")
        users = user_repository.get_all()
        assert len(users) >= 2

    def test_update(self):
        user = user_repository.create("update_me", "hash", role="readonly")
        updated = user_repository.update(user["id"], role="operator")
        assert updated["role"] == "operator"

    def test_update_not_found(self):
        assert user_repository.update(99999, role="admin") is None

    def test_delete(self):
        user = user_repository.create("delete_me", "hash")
        assert user_repository.delete(user["id"]) is True
        assert user_repository.get_by_id(user["id"]) is None

    def test_delete_not_found(self):
        assert user_repository.delete(99999) is False

    def test_count(self):
        before = user_repository.count()
        user_repository.create("count_me", "hash")
        assert user_repository.count() == before + 1

    def test_update_last_login(self):
        user = user_repository.create("lastlogin", "hash")
        user_repository.update_last_login(user["id"])
        fetched = user_repository.get_by_id(user["id"])
        assert fetched["last_login"] is not None


class TestFilterRepository:
    def test_create(self):
        f = filter_repository.create("critical", "subject", "error")
        assert f["category"] == "critical"
        assert f["field"] == "subject"
        assert f["value"] == "error"
        assert f["enabled"] is True

    def test_get_all(self):
        filter_repository.create("high", "subject", "urgent")
        filter_repository.create("high", "sender", "boss")
        filters = filter_repository.get_all()
        assert len(filters) >= 2

    def test_get_by_category(self):
        filter_repository.create("critical", "subject", "error")
        filter_repository.create("critical", "subject", "fail")
        filter_repository.create("normal", "subject", "hello")
        criticals = filter_repository.get_by_category("critical")
        assert len(criticals) == 2
        normals = filter_repository.get_by_category("normal")
        assert len(normals) == 1

    def test_update(self):
        f = filter_repository.create("high", "subject", "old")
        updated = filter_repository.update(f["id"], value="new")
        assert updated["value"] == "new"

    def test_update_not_found(self):
        assert filter_repository.update(99999, value="x") is None

    def test_delete(self):
        f = filter_repository.create("ignore", "subject", "spam")
        assert filter_repository.delete(f["id"]) is True
        assert filter_repository.get_by_category("ignore") == []

    def test_delete_not_found(self):
        assert filter_repository.delete(99999) is False

    def test_delete_by_category(self):
        filter_repository.create("critical", "subject", "err1")
        filter_repository.create("critical", "subject", "err2")
        deleted = filter_repository.delete_by_category("critical")
        assert deleted == 2
        assert filter_repository.get_by_category("critical") == []

    def test_delete_by_category_nonexistent(self):
        assert filter_repository.delete_by_category("nonexistent") == 0

    def test_replace_all(self):
        filter_repository.create("critical", "subject", "old")
        rules = [
            {"category": "high", "field": "subject", "value": "urgent"},
            {"category": "ignore", "field": "sender", "value": "noreply"},
        ]
        count = filter_repository.replace_all(rules)
        assert count == 2
        all_filters = filter_repository.get_all()
        assert len(all_filters) == 2
        assert all_filters[0]["category"] == "high"

    def test_get_as_rules(self):
        filter_repository.create("high", "subject", "URGENT")
        filter_repository.create("critical", "subject", "ERROR")
        rules = filter_repository.get_as_rules()
        assert "high" in rules
        assert "critical" in rules
        assert any(r["value"] == "urgent" for r in rules["high"])


class TestAuditRepository:
    def test_log(self):
        entry = audit_repository.log(
            user_id=1, username="admin", action="login",
            resource="auth", details="Login exitoso", ip_address="127.0.0.1",
        )
        assert entry["action"] == "login"
        assert entry["username"] == "admin"
        assert entry["ip_address"] == "127.0.0.1"

    def test_get_recent(self):
        audit_repository.log(user_id=1, username="admin", action="login")
        audit_repository.log(user_id=1, username="admin", action="logout")
        entries = audit_repository.get_recent(limit=10)
        assert len(entries) >= 2
        assert entries[0]["action"] == "logout"

    def test_get_recent_default_limit(self):
        for i in range(5):
            audit_repository.log(user_id=1, username="admin", action=f"action_{i}")
        entries = audit_repository.get_recent()
        assert len(entries) == 5

    def test_log_with_none_user_id(self):
        entry = audit_repository.log(user_id=None, username="system", action="startup")
        assert entry["user_id"] is None
        assert entry["username"] == "system"


class TestSettingRepository:
    def test_set_and_get(self):
        setting_repository.set("test_key", "test_value")
        assert setting_repository.get("test_key") == "test_value"

    def test_get_default(self):
        assert setting_repository.get("nonexistent", "default_val") == "default_val"

    def test_get_empty_default(self):
        assert setting_repository.get("no_such_key") == ""

    def test_update_existing(self):
        setting_repository.set("key1", "old")
        setting_repository.set("key1", "new")
        assert setting_repository.get("key1") == "new"

    def test_get_all(self):
        setting_repository.set("k1", "v1")
        setting_repository.set("k2", "v2")
        all_s = setting_repository.get_all()
        assert all_s["k1"] == "v1"
        assert all_s["k2"] == "v2"
        assert len(all_s) >= 2


class TestHealthRepository:
    def test_log(self):
        acc = account_repository.create("health@test.com", "pass")
        hc = health_repository.log(acc["id"], status="ok", latency_ms=150)
        assert hc["account_id"] == acc["id"]
        assert hc["status"] == "ok"
        assert hc["latency_ms"] == 150
        assert hc["consecutive_errors"] == 0

    def test_log_with_error(self):
        acc = account_repository.create("health2@test.com", "pass")
        hc = health_repository.log(acc["id"], status="error", latency_ms=0,
                                    consecutive_errors=3, error_message="Connection timeout")
        assert hc["status"] == "error"
        assert hc["consecutive_errors"] == 3
        assert hc["error_message"] == "Connection timeout"

    def test_get_summary(self):
        acc = account_repository.create("health3@test.com", "pass")
        health_repository.log(acc["id"], status="ok", latency_ms=100)
        health_repository.log(acc["id"], status="error", latency_ms=0)
        summary = health_repository.get_summary()
        assert len(summary) >= 1
        latest = summary[0]
        assert latest["account_id"] == acc["id"]

    def test_cleanup(self):
        acc = account_repository.create("health4@test.com", "pass")
        health_repository.log(acc["id"], status="ok", latency_ms=50)
        deleted = health_repository.cleanup(days=0)
        assert deleted >= 1
        summary = health_repository.get_summary()
        assert len(summary) == 0
