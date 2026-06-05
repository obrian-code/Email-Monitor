# Email Monitor Manager — Contexto para Agentes

## Descripción
Plataforma de monitoreo y administración de correos IMAP. Revisa bandejas, clasifica por prioridad, detecta rebotes, notifica vía Telegram y expone dashboard web administrativo.

## Stack
- Python 3.x (sin framework pesado)
- IMAP SSL (imaplib)
- Telegram Bot API (requests)
- Flask 3.x + Jinja2
- SQLAlchemy 2.x (ORM)
- SQLite3 / PostgreSQL
- python-dotenv

## Estructura del proyecto

```
email_monitor/
├── app.py                     # Flask dashboard (entry point principal)
├── worker.py                  # Bot loop sin web
│
├── data/                      # Datos de importación (JSON)
│   ├── filters.json           # Reglas de clasificación de correos
│   └── emails.json            # Cuentas IMAP para importación inicial
│
├── monitor/                   # Paquete principal
│   ├── auth/
│   │   ├── routes.py          # Login/logout
│   │   └── decorators.py      # @login_required, @role_required
│   ├── core/
│   │   ├── config.py          # Variables de entorno
│   │   ├── database.py        # Inicialización DB
│   │   └── logging.py         # Logging config
│   ├── database/
│   │   ├── models.py          # Modelos ORM (User, Account, Email, etc.)
│   │   └── repositories/      # Capa de persistencia (CRUD)
│   ├── email/
│   │   ├── client.py          # EmailClient (conexión IMAP)
│   │   └── classifier.py      # Clasificación de correos
│   ├── notifications/
│   │   ├── telegram.py        # Notificaciones Telegram
│   │   ├── email_notifier.py  # Notificaciones por email SMTP
│   │   ├── report.py          # Reporte diario resumido
│   │   └── webhook.py         # Webhooks para eventos
│   ├── services/
│   │   ├── monitor_service.py # Monitor loop + estado compartido
│   │   ├── auth_service.py    # Lógica de autenticación
│   │   └── account_service.py # Gestión de cuentas
│   └── web/
│       ├── dashboard.py       # Dashboard NOC
│       ├── accounts.py        # CRUD cuentas
│       ├── emails.py          # Historial de correos
│       ├── alerts.py          # Centro de alertas
│       ├── filters.py         # Editor de filtros
│       ├── health.py          # Monitor de salud
│       ├── users.py           # CRUD usuarios
│       └── api.py             # Endpoints REST
│
├── templates/           # 11 templates HTML
│   ├── base.html        # Layout con sidebar NOC + user info
│   ├── login.html       # Pantalla de login
│   ├── index.html       # Dashboard principal
│   ├── accounts.html    # Admin de cuentas
│   ├── account_form.html
│   ├── emails.html      # Historial de correos
│   ├── bounces.html     # Rebotes con búsqueda
│   ├── alerts.html      # Centro de alertas
│   ├── health.html      # Monitor de salud
│   ├── filters.html     # Editor de reglas
│   └── logs.html        # Visor de logs
├── static/
│   └── style.css        # Tema oscuro NOC
│
├── logs/                # Archivos de log rotativos
├── email_monitor.db     # SQLite (autogenerado)
├── requirements.txt
├── .env / .env.example
├── Dockerfile
├── docker-compose.yml
├── setup.bat / setup.sh
├── .github/workflows/ci.yml
│
├── AGENTS.md
├── MEJORAS.md
├── TAREAS.md
└── README.md
```

## Base de datos (SQLAlchemy ORM)

Tablas: `users`, `accounts`, `emails`, `bounces`, `alerts`, `health_log`

Capa ORM completa con SQLAlchemy 2.x:
- `User` — id, username, password_hash, role (admin|operator|readonly), created_at
- `Account` — id, user, password, server, port, active, created_at
- `Email` — uid, account_id (FK), from_addr, subject, category, notified, created_at
- `Bounce` — uid, account_id (FK), from_addr, subject, bounce_type, detected_at
- `Alert` — level, message, account, resolved, created_at
- `HealthLog` — account_id (FK), status, latency_ms, checked_at

**Configurable vía `DATABASE_URL`:**
```bash
# SQLite (default)
DATABASE_URL=sqlite:///email_monitor.db

# PostgreSQL
DATABASE_URL=postgresql://user:pass@localhost:5432/email_monitor
```

Migración automática desde JSON legacy al iniciar.

## Convenciones
- Logging con `logging` estándar
- Estado compartido vía `main.bot_state` (dict global)
- `database.py` como única capa de persistencia
- ORM con `scoped_session` para seguridad en hilos
- Funciones sin docstrings
- Templates Jinja2 con theme oscuro NOC

## Archivos clave

### `app.py`
Entrada principal. Inicia Flask + bot en background thread.
Rutas web + API REST en un solo archivo (18 rutas, 9 endpoints API).
Incluye login/logout, decoradores `@login_required`/`@role_required`, y `current_user` en context processor.

### `worker.py`
- `run_bot()` — loop en `threading.Thread`
- `bot_state` — dict compartido con Flask (stats, cuentas, logs)
- `start_bot()` / `stop_bot()` — control del hilo
- Persiste en SQLAlchemy: emails, bounces, alertas, health

### `monitor/core/database.py`
- Modelos ORM declarativos con `declarative_base`
- `Session` — sesión scoped thread-safe
- `init_db()` — crea tablas con `Base.metadata.create_all`
- `import_from_json()` — migración única desde `data/emails.json` y `data/filters.json`
- CRUD completo retornando `dict` para compatibilidad

### `monitor/email/classifier.py`
Clasifica en: `bounce`, `ignore`, `critical`, `high`, `client`, `normal`
Usa reglas hardcodeadas por defecto + reglas configurables vía repositorio `filter_repository`.

## Problemas conocidos (resueltos)
- ✅ Token de Telegram ya no se loggea
- ✅ `run.py` arreglado
- ✅ `EmailClient` con `disconnect()` y context manager
- ✅ `requirements.txt` completo (python-dotenv, requests, flask, sqlalchemy)
- ✅ `senders.trusted`/`clients` ahora se usan en clasificación
- ✅ SQLAlchemy ORM reemplazó SQLite3 raw
- ✅ Soporte nativo para PostgreSQL (solo cambiar DATABASE_URL)
- ✅ Roles de usuario (admin / operator / readonly)
- ✅ Login/logout con Flask session + decoradores de rol
- ✅ Cleanup de recursos al detener Flask/worker

## Endpoints del dashboard

| Ruta | Descripción |
|------|-------------|
| `/` | Dashboard NOC |
| `/accounts` | Gestión de cuentas |
| `/accounts/new` | Crear cuenta |
| `/accounts/<id>/edit` | Editar cuenta |
| `/accounts/<id>/delete` | Eliminar cuenta |
| `/emails` | Historial con filtros |
| `/bounces` | Rebotes con búsqueda |
| `/alerts` | Centro de alertas |
| `/alerts/<id>/resolve` | Resolver alerta |
| `/health` | Monitor de salud |
| `/filters` | Editor de reglas |
| `/filters/save` | Guardar reglas |
| `/logs` | Visor de logs |
| `/api/*` | Endpoints JSON |

## Comandos
```bash
pip install -r requirements.txt
python app.py           # Dashboard + bot
python worker.py        # Solo bot
```
