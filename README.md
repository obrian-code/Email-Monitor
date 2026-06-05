# Email Monitor Manager 📧

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-black)](https://flask.palletsprojects.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-red)](https://sqlalchemy.org)

Plataforma de monitoreo y administración de correos IMAP. Revisa bandejas, clasifica por prioridad, detecta rebotes, notifica vía Telegram y expone dashboard web NOC con autenticación por roles.

## Funcionalidades

- **Monitoreo IMAP** multi-cuenta con SSL, backoff exponencial y timeout configurable
- **Clasificación**: critical, high, client, bounce, ignore, normal
- **Notificaciones Telegram** con formato HTML y emojis por categoría
- **Dashboard web NOC** con tarjetas en vivo, auto-refresh, toggle claro/oscuro
- **API REST** protegida (17 endpoints + export CSV + backup)
- **3 roles**: admin, operator, readonly
- **Base de datos**: SQLAlchemy 2.x — SQLite local o PostgreSQL
- **Configuración** de parámetros del bot desde el dashboard
- **Backup y restauración** de la base de datos en JSON

## Inicio rápido

```bash
pip install -r requirements.txt
python app.py
```

Abrir en http://localhost:5000 — **admin** / **admin**

## Variables de entorno (`.env`)

```dotenv
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
IMAP_TIMEOUT=30
CHECK_INTERVAL=30
RETRY_INTERVAL=60
MAX_RETRY_BACKOFF=300

TELEGRAM_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
TELEGRAM_CHAT_ID=-1234567890

DATABASE_URL=sqlite:///email_monitor.db
# DATABASE_URL=postgresql://user:pass@localhost:5432/email_monitor
```

## Dashboard

| Ruta | Descripción |
|------|-------------|
| `/` | Dashboard NOC con tarjetas, estado de cuentas, alertas, categorías |
| `/accounts` | CRUD de cuentas IMAP (admin/operator) |
| `/emails` | Historial con filtros y paginación |
| `/bounces` | Rebotes con paginación y búsqueda |
| `/alerts` | Centro de alertas con paginación |
| `/alerts/<id>/resolve` | Resolver alerta |
| `/health` | Monitor de salud por cuenta |
| `/filters` | Editor visual de reglas de clasificación (admin/operator) |
| `/logs` | Visor de logs en tiempo real |
| `/users` | CRUD de usuarios (admin) |
| `/settings` | Configuración del bot (admin) |
| `/audit` | Registro de auditoría (admin) |

## API REST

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
| `POST /api/bot/start` | Iniciar bot (admin/operator) |
| `POST /api/bot/stop` | Detener bot (admin/operator) |
| `POST /api/bot/report` | Enviar reporte diario manual |
| `GET /api/backup` | Descargar backup JSON (admin) |
| `POST /api/backup/restore` | Restaurar backup (admin) |
| `POST /api/webhook/test` | Probar webhook (admin) |
| `POST /api/bot/retry` | Reintentar notificaciones fallidas (admin/operator) |

## Estructura

```
email_monitor/
├── app.py                    # Entry point (Flask + bot en background)
├── worker.py                 # Solo bot (sin Flask)
├── monitor/
│   ├── core/                 # Config, database engine, logging
│   ├── database/
│   │   ├── models.py         # 7 modelos ORM
│   │   └── repositories/     # 10 repositorios (CRUD)
│   ├── email/                # Cliente IMAP + clasificador
│   ├── notifications/        # Telegram, SMTP, reportes, webhooks
│   ├── services/             # Monitor loop, accounts, auth
│   ├── auth/                 # Login/logout + decoradores de rol + CSRF
│   └── web/                  # 10 blueprints Flask
├── tests/                   # 132 tests (pytest)
├── templates/                # 17 templates Jinja2 (tema NOC claro/oscuro)
├── static/style.css
├── Dockerfile + docker-compose.yml
├── docs/                     # Documentación para otros agentes IA
│   ├── AGENTS.md              # Contexto técnico completo
│   ├── MEJORAS.md             # Historial de mejoras implementadas
│   └── TAREAS.md              # Plan de trabajo y fases
├── setup.bat / setup.sh
└── .env / .env.example
```

## Docker

```bash
docker-compose up -d
```

## Documentación para otros agentes IA

Los archivos en `docs/` están diseñados para que cualquier agente IA retome el proyecto sin necesidad de leer todo el código base:

- [`docs/AGENTS.md`](docs/AGENTS.md) — Contexto técnico completo: estructura, modelos, convenciones, archivos clave, endpoints y comandos
- [`docs/MEJORAS.md`](docs/MEJORAS.md) — Historial detallado de cada mejora implementada con referencias a archivos y métodos
- [`docs/TAREAS.md`](docs/TAREAS.md) — Plan de trabajo organizado en fases con checklist de tareas completadas y pendientes
