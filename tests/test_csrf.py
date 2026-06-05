from unittest.mock import patch, MagicMock
import pytest
from monitor.auth.csrf import generate_csrf_token, csrf_required


class TestCSRFToken:
    def test_generate_creates_token_in_session(self):
        with patch("monitor.auth.csrf.session", {}) as mock_session:
            token = generate_csrf_token()
            assert token is not None
            assert isinstance(token, str)
            assert len(token) > 0
            assert mock_session["_csrf_token"] == token

    def test_generate_returns_same_token(self):
        with patch("monitor.auth.csrf.session", {"_csrf_token": "existing_token"}) as mock_session:
            token = generate_csrf_token()
            assert token == "existing_token"

    def test_generate_creates_hex_token(self):
        with patch("monitor.auth.csrf.session", {}) as mock_session:
            token = generate_csrf_token()
            assert all(c in "0123456789abcdef" for c in token)


class TestCSRFRequired:
    def test_get_request_passes(self):
        mock_func = MagicMock(return_value="ok")
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "GET"

        with patch("monitor.auth.csrf.request", mock_request):
            result = wrapped()

        assert result == "ok"
        mock_func.assert_called_once()

    def test_post_with_valid_token_form(self):
        mock_func = MagicMock(return_value="ok")
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.form = {"_csrf_token": "valid_token"}
        mock_request.headers = {}

        mock_session = {"_csrf_token": "valid_token"}

        with patch("monitor.auth.csrf.request", mock_request):
            with patch("monitor.auth.csrf.session", mock_session):
                result = wrapped()

        assert result == "ok"

    def test_post_with_valid_token_header(self):
        mock_func = MagicMock(return_value="ok")
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.form = {}
        mock_request.headers = {"X-CSRF-Token": "header_token"}

        mock_session = {"_csrf_token": "header_token"}

        with patch("monitor.auth.csrf.request", mock_request):
            with patch("monitor.auth.csrf.session", mock_session):
                result = wrapped()

        assert result == "ok"

    def test_post_without_token_aborts(self):
        mock_func = MagicMock()
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.form = {}
        mock_request.headers = {}

        mock_session = {"_csrf_token": "expected"}

        with patch("monitor.auth.csrf.request", mock_request):
            with patch("monitor.auth.csrf.session", mock_session):
                with pytest.raises(Exception):
                    wrapped()

        mock_func.assert_not_called()

    def test_post_with_wrong_token_aborts(self):
        mock_func = MagicMock()
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.form = {"_csrf_token": "wrong_token"}
        mock_request.headers = {}

        mock_session = {"_csrf_token": "expected_token"}

        with patch("monitor.auth.csrf.request", mock_request):
            with patch("monitor.auth.csrf.session", mock_session):
                with pytest.raises(Exception):
                    wrapped()

        mock_func.assert_not_called()

    def test_post_missing_session_token_aborts(self):
        mock_func = MagicMock()
        wrapped = csrf_required(mock_func)

        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.form = {"_csrf_token": "some_token"}
        mock_request.headers = {}

        mock_session = {}

        with patch("monitor.auth.csrf.request", mock_request):
            with patch("monitor.auth.csrf.session", mock_session):
                with pytest.raises(Exception):
                    wrapped()

        mock_func.assert_not_called()
