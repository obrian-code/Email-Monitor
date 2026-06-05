# Email Monitor Manager 📧

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-black)](https://flask.palletsprojects.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-red)](https://sqlalchemy.org)

Plataforma de monitoreo y administración de correos IMAP. Revisa bandejas, clasifica por prioridad, detecta rebotes, notifica vía Telegram y expone dashboard web NOC con autenticación por roles.

## Funcionalidades

- **Monitoreo IMAP** multi-cuenta con SSL, backoff exponencial y timeout configurable
- **Clasificación**: critical, high, client, bounce, ignore, normal
- **Notificaciones Telegram** con formato HTML y emojis por categoría
- **Dashboard web NOC** con tarjetas en vivo, auto-refresh cada 5s/10s
- **API REST** protegida (9 endpoints)
- **3 roles**: admin, operator, readonly
- **Base de datos**: SQLAlchemy 2.x — SQLite local o PostgreSQL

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
| `/bounces` | Rebotes detectados |
| `/alerts` | Centro de alertas con resolución |
| `/health` | Monitor de salud por cuenta |
| `/filters` | Editor visual de reglas de clasificación (admin/operator) |
| `/logs` | Visor de logs en tiempo real |

## API REST

`GET /api/stats`, `/api/health`, `/api/accounts`, `/api/emails`, `/api/bounces`, `/api/alerts`, `/api/bot/status`
`POST /api/bot/start`, `/api/bot/stop` (admin/operator)

## Estructura

```
email_monitor/
├── app.py                    # Entry point (Flask + bot en background)
├── worker.py                 # Solo bot (sin Flask)
├── monitor/
│   ├── core/                 # Config, database engine, logging
│   ├── database/
│   │   ├── models.py         # 9 modelos ORM
│   │   └── repositories/     # 9 repositorios (CRUD)
│   ├── email/                # Cliente IMAP + clasificador
│   ├── notifications/        # Telegram notifier
│   ├── services/             # Monitor loop, accounts, auth
│   ├── auth/                 # Login/logout + decoradores de rol
│   └── web/                  # 8 blueprints Flask (dashboard + API)
├── templates/                # 11 templates Jinja2 (tema NOC)
├── static/style.css
├── Dockerfile + docker-compose.yml
├── setup.bat / setup.sh
└── .env / .env.example
```

## Docker

```bash
docker-compose up -d
```
