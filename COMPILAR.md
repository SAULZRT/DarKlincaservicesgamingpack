# 🔨 Guía de Compilación - Un Solo Ejecutable

## Método 1: Script Automático (Más Fácil) ⭐

### Windows:
```bash
cd src
COMPILAR.bat
```

### Linux/Mac:
```bash
cd src
python build_secure.py
```

---

## Método 2: Usando el archivo .spec (Recomendado)

```bash
cd src
pyinstaller main.spec --clean
```

El ejecutable se generará en: `dist/main.exe`

---

## Método 3: Compilación Manual con PyInstaller

```bash
cd src
pyinstaller --onefile --windowed ^
  --icon=../assets/DarKlinca_services.ico ^
  --add-data=games_config.json:. ^
  --add-data=../assets/DarKlinca_services.ico:assets ^
  --add-data=DarKlinca_services.png:assets ^
  --add-data=../DarKlinca.gif:assets ^
  --add-data=DarKlinca.gif:assets ^
  --hidden-import=PyQt6 ^
  --hidden-import=yt_dlp ^
  --hidden-import=selenium ^
  --hidden-import=bs4 ^
  --hidden-import=wmi ^
  --collect-all=PyQt6 ^
  --noconsole ^
  main.py
```

---

## Requisitos Previos

1. **Python 3.8+** instalado
2. **PyInstaller** instalado (ya está instalado ✓)
3. **Todas las dependencias** instaladas:
   ```bash
   pip install -r ../read/requirements.txt
   ```

---

## ¿Qué se Incluye en el Ejecutable?

✅ Todos los módulos Python del proyecto  
✅ GIF animado (DarKlinca.gif)  
✅ Iconos y recursos gráficos  
✅ Configuración de juegos  
✅ Todas las dependencias (PyQt6, yt_dlp, etc.)  
✅ Sistema de seguridad y protecciones  

---

## Solución de Problemas

### Error: "No module named 'xxx'"
- Instala las dependencias: `pip install -r ../read/requirements.txt`

### Error: "FFmpeg not found"
- FFmpeg se descarga automáticamente la primera vez que se usa la función de música

### El ejecutable es muy grande
- Es normal, incluye Python y todas las librerías
- Puedes usar UPX para comprimir (ya está habilitado en el .spec)

### El GIF no aparece
- Verifica que el archivo `DarKlinca.gif` exista en la raíz del proyecto o en `src/`

---

## Resultado

Después de compilar, tendrás un **solo archivo ejecutable** (`main.exe`) que contiene todo lo necesario para ejecutar la aplicación sin necesidad de Python instalado.

**Ubicación del ejecutable:** `dist/main.exe`

