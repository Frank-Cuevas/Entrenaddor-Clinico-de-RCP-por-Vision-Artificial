@echo off
title Entrenador de RCP con Guia Animada
chcp 65001 > nul
cls

echo ============================================================
echo           INICIANDO ENTRENADOR DE RCP (GUIA 2D)
echo ============================================================
echo.

if not exist ".\.venv\Scripts\python.exe" (
    echo Error: No se encontro el entorno virtual .venv en esta carpeta.
    echo Asegurate de estar ejecutando este archivo dentro de la carpeta del proyecto.
    echo.
    pause
    exit /b 1
)

echo Ejecutando aplicacion con el entorno Python del proyecto...
echo.
.\.venv\Scripts\python.exe main.py

if %errorlevel% neq 0 (
    echo.
    echo ============================================================
    echo La aplicacion se cerro con un codigo de error: %errorlevel%
    echo ============================================================
    echo.
    pause
)
