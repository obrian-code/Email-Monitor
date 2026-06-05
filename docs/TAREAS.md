# Plan de Trabajo — Email Monitor Manager

## Estado actual (2026-06-05)
Plataforma completa de monitoreo y administración de correos IMAP.

---

## ✅ Fase 1 — Correcciones urgentes

- [x] Eliminar logging del token de Telegram
- [x] Arreglar `run.py`
- [x] Completar `requirements.txt`
- [x] Agregar `disconnect()` y context manager a `EmailClient`
- [x] `senders.trusted`/`clients` ahora se usan en clasificación

---

## ✅ Fase 2 — Detección de rebotes

- [x] Sección `bounce` en `filters.json`
- [x] Categoría `bounce` en `filters.py` (prioritaria sobre `ignore`)
- [x] Formato `🚫 CORREO RECHAZADO` en Telegram
- [x] Persistencia en base de datos (`bounces` table)

---

## ✅ Fase 3 — SQLAlchemy ORM

- [x] Migración de SQLite3 raw → SQLAlchemy 2.x declarativo
- [x] Modelos: Account, Email, Bounce, Alert, HealthLog
- [x] `scoped_session` thread-safe
- [x] `DATABASE_URL` configurable vía `.env`
- [x] Soporte nativo PostgreSQL (solo cambiar URL)
- [x] Importación automática desde `data/emails.json` y `data/filters.json` vía `import_from_json()`
- [x] API pública idéntica (mismas funciones, mismos retornos)
- [x] Sin cambios en `main.py` ni `app.py`

---

## ✅ Fase 4 — Dashboard NOC completo

### Panel principal
- [x] Tarjetas NOC: cuentas, conectadas, errores, rebotes, correos hoy, alertas
- [x] Estado de cuentas en vivo con indicadores 🟢🟡🔴
- [x] Feed de alertas recientes
- [x] Barras de categorías
- [x] Últimos eventos del sistema
- [x] Auto-refresh cada 5s (estado) y 10s (stats)

### Cuentas IMAP
- [x] Tabla administrable con estado, latencia, última revisión
- [x] Crear cuenta desde web
- [x] Editar cuenta (usuario, pass, servidor, puerto, activa)
- [x] Eliminar cuenta
- [x] Activar/desactivar cuenta
- [x] Probar conexión IMAP desde el formulario de cuentas

### Historial de correos
- [x] Almacenamiento de metadatos en SQLAlchemy
- [x] Filtros por cuenta, categoría, búsqueda textual
- [x] Paginación real

### Centro de alertas
- [x] Alertas con niveles: INFO, WARNING, ERROR, CRITICAL
- [x] Resolver alertas individualmente
- [x] Filtro: todas / solo sin resolver
- [x] Paginación

### Monitor de salud
- [x] Estado por cuenta con latencia en ms
- [x] Health checks automáticos desde el bot

### Editor de filtros
- [x] Interfaz visual tipo tags (sin tocar JSON)
- [x] Críticos, altos, clientes, rebotes, ignorar, remitentes
- [x] Agregar/quitar palabras con clic

### Rebotes
- [x] Historial con paginación y búsqueda textual
- [x] Detalle: cuenta, remitente, asunto, fecha

### Logs
- [x] Visor en tiempo real
- [x] Filtro por nivel (ERROR, WARNING, INFO, DEBUG)

### API REST
- [x] `/api/stats`, `/api/health`, `/api/accounts`
- [x] `/api/emails`, `/api/bounces`, `/api/alerts`
- [x] `/api/bot/status`, `/api/bot/start`, `/api/bot/stop`

### Diseño
- [x] Sidebar fija con navegación completa
- [x] Tema NOC con toggle claro/oscuro persistente
- [x] Indicador de estado del bot en vivo
- [x] Badge de alertas no resueltas (auto-refresh)
- [x] Responsive (adaptado a mobile)
- [x] Tarjetas con colores semánticos y sombras

---

## ✅ Fase 5 — Mejoras de robustez

- [x] Backoff exponencial en reconexiones IMAP (2^n hasta MAX_RETRY_BACKOFF)
- [x] `IMAP_TIMEOUT` configurable desde `.env` y desde dashboard
- [x] Rotación de logs (`RotatingFileHandler`, 5MB × 5 archivos)
- [x] Paginación real en historial de correos, rebotes y alertas

---

## ✅ Fase 6 — Tests unitarios

- [x] `tests/test_database.py` — CRUD accounts + alerts (15)
- [x] `tests/test_filters.py` — Clasificación: bounce, ignore, critical, high, client, normal (15)
- [x] `tests/test_email_client.py` — Conexión, desconexión, fetch, context manager (6)
- [x] `tests/test_notifier.py` — 5 formatos de notificación según categoría (6)
- [x] `tests/test_main.py` — Singleton, estado, logs, notificaciones (9)
- [x] `tests/test_repositories.py` — email, bounce, user, filter, audit, setting, health (53)
- [x] `tests/test_csrf.py` — CSRF tokens + decorador @csrf_required (9)
- [x] `tests/test_webhook.py` — Webhook fire, headers, settings fallback (14)
- [x] **132 tests, todos pasando**

---

## ✅ Fase 7 — DevOps

- [x] `Dockerfile` (python:3.13-slim)
- [x] `docker-compose.yml` (volúmenes persistentes + restart)
- [x] `.github/workflows/ci.yml` (lint + test en cada push)
- [x] `setup.bat` (Windows)
- [x] `setup.sh` (Unix con venv)

---

## ✅ Fase 8 — Autenticación y roles

- [x] Tabla `users` con password hashing (werkzeug)
- [x] Usuario `admin` creado automáticamente al primer inicio (admin/admin)
- [x] Login/logout con Flask session
- [x] Tres roles: admin / operator / readonly
- [x] Decoradores `@login_required` / `@role_required` para rutas web
- [x] Decoradores `@api_login_required` / `@api_role_required` para API REST
- [x] Sidebar condicional según rol
- [x] Protección completa de rutas y API con 401/403
- [x] Gestión de usuarios desde el dashboard (admin CRUD)

---

## ✅ Fase 9 — Notificaciones avanzadas

- [x] Alertas por Telegram en fallos de conexión
- [x] Dashboard de notificaciones con historial de envíos
- [x] Reporte diario automático por Telegram
- [x] Webhooks para eventos (bounce, alerta, email)
- [x] Exportar datos a CSV (correos, rebotes, alertas)
- [x] Gráfico de tendencias en dashboard (Chart.js)

---

## ✅ Fase 10 — Dashboard avanzado

- [x] Prueba de conexión IMAP desde el formulario
- [x] Toggle claro/oscuro persistente en sidebar
- [x] Paginación en rebotes y alertas
- [x] Configuración del bot desde el dashboard (`/settings`)
- [x] Backup y restauración de base de datos (JSON)

---

---

## ✅ Fase 11 — Seguridad y pulido

- [x] Páginas de error personalizadas (404, 500, 403)
- [x] Límite de intentos de login (rate limiting: 5 intentos / 5 min por IP)
- [x] CSRF protection en formularios (`@csrf_required` en todas las rutas POST)
- [x] Prueba de webhook manual desde el dashboard
- [x] Endpoint de health check (`GET /health` → `{"status": "ok"}`)

---

## ✅ Fase 12 — UX y operaciones

- [x] Vista previa del cuerpo del correo
- [x] Selector de rango de fechas en historiales
- [x] Audit log viewer (interfaz para audit_logs)
- [x] Reintento de notificaciones fallidas

---

## Cómo ejecutar ahora
```bash
pip install -r requirements.txt
python app.py        # Dashboard + bot
python worker.py     # Solo bot (sin web)
```
