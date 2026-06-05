# Email Monitor Manager — Contexto para Agentes IA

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

## Instrucciones para el agente
- NO modifiques archivos `.md` a menos que se te solicite explícitamente
- NO modifiques `data/emails.json` ni `.env` — contienen credenciales reales
- Antes de crear un archivo, verifica si existe uno similar como referencia de estilo
- Usa logging estándar (`logging`), sin print
- Los templates usan Jinja2 con clases CSS tipo NOC
- Los commits deben tener mensajes descriptivos en español
- Prefiere editar archivos existentes sobre crear nuevos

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
│   │   ├── routes.py          # Login/logout (rate limiting incluido)
│   │   ├── decorators.py      # @login_required, @role_required
│   │   └── csrf.py            # CSRF token generation + @csrf_required
│   ├── core/
│   │   ├── config.py          # Variables de entorno
│   │   ├── database.py        # Inicialización DB
│   │   └── logging.py         # Logging config
│   ├── database/
│   │   ├── models.py          # Modelos ORM (User, Account, Email, Setting, etc.)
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
│       ├── settings.py        # Configuración del bot
│       ├── audit.py           # Visor de auditoría
│       └── api.py             # Endpoints REST
│
├── tests/               # 50 tests unitarios (pytest)
│   ├── test_database.py
│   ├── test_filters.py
│   ├── test_email_client.py
│   ├── test_notifier.py
│   └── test_main.py
├── templates/           # 17 templates HTML
│   ├── base.html        # Layout con sidebar NOC + user info
│   ├── login.html       # Pantalla de login
│   ├── index.html       # Dashboard principal
│   ├── accounts.html    # Admin de cuentas
│   ├── account_form.html
│   ├── emails.html      # Historial de correos
│   ├── bounces.html     # Rebotes con paginación y búsqueda
│   ├── alerts.html      # Centro de alertas con paginación
│   ├── health.html      # Monitor de salud
│   ├── filters.html     # Editor de reglas
│   ├── logs.html        # Visor de logs
│   ├── users.html       # CRUD usuarios
│   ├── user_form.html   # Formulario usuario
│   ├── notifications.html # Historial de notificaciones
│   ├── settings.html    # Configuración del bot
│   ├── error.html       # Páginas de error (404, 403, 500)
│   └── audit.html       # Visor de auditoría
├── static/
│   └── style.css        # Tema NOC con soporte claro/oscuro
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
├── AGENTS.md            # Este archivo
├── MEJORAS.md           # Historial de mejoras
├── TAREAS.md            # Plan de trabajo
└── README.md            # Documentación general
```

## Base de datos (SQLAlchemy ORM)

Tablas: `users`, `accounts`, `emails`, `bounces`, `alerts`, `health_log`, `settings`

Capa ORM completa con SQLAlchemy 2.x:
- `User` — id, username, password_hash, role (admin|operator|readonly), created_at
- `Account` — id, user, password, server, port, active, created_at
- `Email` — uid, account_id (FK), from_addr, subject, category, notified, created_at
- `Bounce` — uid, account_id (FK), from_addr, subject, bounce_type, detected_at
- `Alert` — level, message, account, resolved, created_at
- `HealthLog` — account_id (FK), status, latency_ms, checked_at
- `Setting` — key, value (configuración del bot persistente)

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
- Estado compartido vía `EmailMonitorService._instance` (singleton)
- `database.py` como única capa de persistencia
- ORM con `scoped_session` para seguridad en hilos
- Funciones sin docstrings
- Templates Jinja2 con theme NOC (claro/oscuro toggle)
- Configuración leída desde DB (tabla `settings`) con fallback a `.env`

## Archivos clave

### `app.py`
Entrada principal. Inicia Flask + bot en background thread.
Registra 10 blueprints (auth, dashboard, accounts, emails, bounces, alerts, health, filters, logs, users, settings, api).

### `worker.py`
- `run_bot()` — loop en `threading.Thread`
- `bot_state` — dict compartido con Flask (stats, cuentas, logs)
- `start_bot()` / `stop_bot()` — control del hilo - Persiste en SQLAlchemy: emails, bounces, alertas, health

### `monitor/core/database.py`
- Modelos ORM declarativos con `declarative_base`
- `Session` — sesión scoped thread-safe
- `init_db()` — crea tablas con `Base.metadata.create_all`
- `import_from_json()` — migración única desde `data/emails.json` y `data/filters.json`
- CRUD completo retornando `dict` para compatibilidad

### `monitor/email/classifier.py`
Clasifica en: `bounce`, `ignore`, `critical`, `high`, `client`, `normal`
Usa reglas hardcodeadas por defecto + reglas configurables vía repositorio `filter_repository`.

### `monitor/services/monitor_service.py`
Singleton `EmailMonitorService`. Parámetros (CHECK_INTERVAL, IMAP_TIMEOUT, RETRY_INTERVAL, etc.) se leen desde la tabla `settings` con fallback a `Config`.

### `monitor/notifications/telegram.py`
Lee token y chat_id desde la tabla `settings` con fallback a variables de entorno.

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
| `/emails` | Historial con filtros y paginación |
| `/bounces` | Rebotes con paginación y búsqueda |
| `/alerts` | Centro de alertas con paginación |
| `/alerts/<id>/resolve` | Resolver alerta |
| `/health` | Monitor de salud |
| `/filters` | Editor de reglas |
| `/filters/save` | Guardar reglas |
| `/logs` | Visor de logs |
| `/users` | CRUD usuarios (solo admin) |
| `/settings` | Configuración del bot (solo admin) |
| `/api/*` | Endpoints REST + export CSV + backup |

## Endpoints API

| Ruta | Descripción |
|------|-------------|
| `GET /api/stats` | Estadísticas generales |
| `GET /api/trends` | Datos para gráfico de tendencias |
| `GET /api/accounts` | Listar cuentas |
| `POST /api/accounts/test` | Probar conexión IMAP |
| `GET /api/emails` | Listar correos |
| `GET /api/emails/export` | Exportar CSV |
| `GET /api/bounces` | Listar rebotes |
| `GET /api/bounces/export` | Exportar CSV |
| `GET /api/alerts` | Listar alertas |
| `GET /api/alerts/export` | Exportar CSV |
| `GET /api/health` | Health checks |
| `GET /api/bot/status` | Estado del bot |
| `POST /api/bot/start` | Iniciar bot |
| `POST /api/bot/stop` | Detener bot |
| `POST /api/bot/report` | Enviar reporte diario manual |
| `GET /api/backup` | Descargar backup JSON (admin) |
| `POST /api/backup/restore` | Restaurar backup (admin) |
| `POST /api/webhook/test` | Probar webhook (admin) |
| `POST /api/bot/retry` | Reintentar notificaciones fallidas (admin/operator) |

## Comandos
```bash
pip install -r requirements.txt
python app.py           # Dashboard + bot
python worker.py        # Solo bot
```
