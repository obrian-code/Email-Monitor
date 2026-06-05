@echo off
REM Email Monitor Manager - Setup Script for Windows
echo ============================================
echo  Email Monitor Manager - Instalacion
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no encontrado. Instala Python 3.10+ desde python.org
    pause
    exit /b 1
)
echo [OK] Python encontrado

REM Create .env if not exists
if not exist ".env" (
    copy .env.example .env >nul
    echo [OK] .env creado desde .env.example
    echo [WARN] Edita .env con tus credenciales
) else (
    echo [OK] .env ya existe
)

REM Install dependencies
echo [..] Instalando dependencias...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Error instalando dependencias
    pause
    exit /b 1
)
echo [OK] Dependencias instaladas

echo.
echo ============================================
echo  Instalacion completada
echo  Ejecuta: python app.py
echo ============================================
pause
