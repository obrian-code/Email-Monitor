#!/bin/bash
# Email Monitor Manager - Setup Script for Unix
set -e

echo "============================================"
echo " Email Monitor Manager - Instalacion"
echo "============================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 no encontrado"
    exit 1
fi
echo "[OK] Python3 encontrado: $(python3 --version)"

# Create .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "[OK] .env creado desde .env.example"
    echo "[WARN] Edita .env con tus credenciales"
else
    echo "[OK] .env ya existe"
fi

# Create venv
if [ ! -d "venv" ]; then
    echo "[..] Creando entorno virtual..."
    python3 -m venv venv
    echo "[OK] Entorno virtual creado"
fi

source venv/bin/activate

# Install dependencies
echo "[..] Instalando dependencias..."
pip install -r requirements.txt
echo "[OK] Dependencias instaladas"

echo ""
echo "============================================"
echo " Instalacion completada"
echo " Ejecuta: source venv/bin/activate && python app.py"
echo "============================================"
