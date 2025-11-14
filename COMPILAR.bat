@echo off
echo ========================================
echo 🔨 COMPILANDO PROYECTO A UN SOLO EXE (Python 3.13.5)
echo ========================================
echo.

REM Cambiar al directorio del script
cd /d "%~dp0"

REM Usar Python 3.13.5 siempre
set PYTHON_EXE="C:\Users\user\AppData\Local\Programs\Python\Python313\python.exe"

echo 🔍 Verificando versión de Python...
%PYTHON_EXE% --version
echo.

echo 🔨 Compilando con PyInstaller...
echo.

REM Compilar usando el archivo .spec
%PYTHON_EXE% -m PyInstaller main.spec --clean

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo ✅ COMPILACIÓN EXITOSA
    echo ========================================
    echo.
    echo 📍 El ejecutable está en: dist\main.exe
    echo.
    echo El archivo incluye:
    echo   ✓ Todos los módulos Python
    echo   ✓ GIFs animados ^(DarKlinca.gif, chrome.gif^)
    echo   ✓ Iconos ^(youtube.ico, discord.ico^)
    echo   ✓ Iconos y recursos
    echo   ✓ Configuraciones
    echo   ✓ Todas las dependencias
    echo.
) else (
    echo.
    echo ========================================
    echo ❌ ERROR EN LA COMPILACIÓN
    echo ========================================
    echo.
    echo Revisa los mensajes de error arriba.
    echo.
)

pause
