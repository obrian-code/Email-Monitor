from monitor.email.classifier import classify_email


class TestBounceClassifier:
    def test_bounce_subject_undelivered(self):
        assert classify_email({"subject": "Undelivered Mail Returned", "from": "someone@x.com"}) == "bounce"

    def test_bounce_subject_delivery_failure(self):
        assert classify_email({"subject": "Mail delivery failed", "from": "someone@x.com"}) == "bounce"

    def test_bounce_sender_mailer_daemon(self):
        assert classify_email({"subject": "Re: invoice", "from": "mailer-daemon@x.com"}) == "bounce"

    def test_bounce_with_rules(self):
        rules = {"bounce": [{"field": "subject", "value": "returned mail"}]}
        assert classify_email({"subject": "Returned Mail", "from": "x@x.com"}, rules) == "bounce"


class TestIgnoreClassifier:
    def test_ignore_subject_spam(self):
        assert classify_email({"subject": "SPAM: buy now", "from": "x@x.com"}) == "ignore"

    def test_ignore_sender_noreply(self):
        assert classify_email({"subject": "Hello", "from": "noreply@x.com"}) == "ignore"


class TestCriticalClassifier:
    def test_critical_subject_error(self):
        assert classify_email({"subject": "Error en sistema", "from": "sys@x.com"}) == "critical"

    def test_critical_subject_urgent(self):
        assert classify_email({"subject": "URGENTE report", "from": "x@x.com"}) == "critical"


class TestHighClassifier:
    def test_high_sender_banco(self):
        assert classify_email({"subject": "Mensaje", "from": "banco@x.com"}) == "high"

    def test_high_subject_pago(self):
        assert classify_email({"subject": "Pago recibido", "from": "cliente@x.com"}) == "high"

    def test_high_with_rules(self):
        rules = {"high": [{"field": "subject", "value": "deposito"}]}
        assert classify_email({"subject": "Deposito confirmado", "from": "x@x.com"}, rules) == "high"


class TestClientClassifier:
    def test_client_sender_cliente(self):
        assert classify_email({"subject": "Hola", "from": "cliente@x.com"}) == "client"

    def test_client_subject_cotizacion(self):
        assert classify_email({"subject": "Cotizacion solicitada", "from": "x@x.com"}) == "client"


class TestNormalClassifier:
    def test_normal_fallback(self):
        assert classify_email({"subject": "Reunion miercoles", "from": "persona@x.com"}) == "normal"

    def test_bounce_overrides_ignore(self):
        email = {"subject": "Undelivered Mail", "from": "noreply@x.com"}
        assert classify_email(email) == "bounce"
