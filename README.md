# DarkLinca Services - Desktop Application

Aplicación de escritorio moderna y completa con gestor de juegos, optimizador de sistema, descargador multimedia y búsqueda web integrada. Con sistema de autenticación Premium para desbloquear todas las funciones avanzadas.

## Características

- **🎮 Game Launcher** - Gestor centralizado de juegos con búsqueda de ejecutables e interfaz intuitiva
- **⚙️ System Optimizer** - Monitoreo y optimización de recursos del sistema con estadísticas en tiempo real
- **🔍 Web Search** - Búsqueda web integrada con motor optimizado
- **🌐 Chrome Search** - Búsqueda profunda mediante Chrome/Selenium con soporte para búsquedas avanzadas
- **📹 YouTube Downloader** - Descarga de videos completos desde YouTube
- **🎵 Music Downloader** - Extracción de audio MP3 desde YouTube
- **🎬 Video Player** - Reproductor multimedia integrado con visualizador de ondas
- **💬 Contact** - Centro de soporte y contacto
- **🔐 Premium System** - Sistema de autenticación KeyAuth con licencias PRO
- **🛠️ Developer Tools** - Muchas herramientas que nos facilitaran tareas y seguridad
- **🎨 Modern UI** - Interfaz oscura con efectos visuales animados y partículas de fondo
- **⚡ Responsive Design** - Botones dinámicos, animaciones suaves y seguimiento del ratón

## Requisitos del Sistema

- **SO**: Windows 10/11
- **Python**: 3.8+
- **RAM**: 2GB mínimo
- **Dependencias principales**:
  - PyQt6 (6.7.1+) - Interfaz gráfica
  - psutil - Monitoreo del sistema
  - yt-dlp - Descarga de YouTube
  - selenium - Búsqueda avanzada
  - BeautifulSoup4 - Parsing de HTML
  - requests - Peticiones HTTP
  - PyQt6-Multimedia - Reproductor multimedia
  - Pillow - Procesamiento de imágenes
  - pycryptodome - Encriptación

## Instalación

1. Clonar el repositorio
```bash
git clone https://github.com/tu-usuario/proyecto_desktop.git
cd proyecto_desktop
```

2. Instalar dependencias
```bash
pip install -r requirements.txt
```

3. Configurar variables de entorno (opcional)
```bash
# Windows CMD
set GEMINI_API_KEY=tu_clave_aqui
set SERPAPI_KEY=tu_clave_aqui

# Windows PowerShell
$env:GEMINI_API_KEY="tu_clave_aqui"
$env:SERPAPI_KEY="tu_clave_aqui"

# Linux/macOS
export GEMINI_API_KEY="tu_clave_aqui"
export SERPAPI_KEY="tu_clave_aqui"
```

## Uso

```bash
python main.py
```

### 🎮 Game Launcher
- **Agregar juego**: Clic en "➕ Agregar" y seleccionar ejecutable
- **Ejecutar**: Doble clic en el juego o botón de reproducción
- **Buscar ejecutables**: Búsqueda automática en el sistema
- **Eliminar**: Clic en "🗑️ Borrar"
- Los juegos se guardan automáticamente en `games_config.json`

### ⚙️ System Optimizer
- **Ver estadísticas**: Monitoreo en tiempo real de CPU, RAM, disco
- **Actualizar**: Clic en "📈 Actualizar" para refrescar datos
- **Optimizar**: Clic en "🚀 Optimizar" para liberar memoria y recursos
- **Estadísticas detalladas**: Procesos activos, velocidad de disco, temperatura

### 🔍 Web Search
- Ingresa tu búsqueda en el cuadro de texto
- Presiona Enter o clic en "🔍 Buscar"
- Resultados con títulos, descripciones y enlaces

### 🌐 Chrome Search (Búsqueda Profunda)
- Búsqueda avanzada mediante Chrome/Selenium
- Resultados más precisos y detallados
- Extrae información directa de sitios web

### 📹 YouTube Downloader
- Pega el enlace del video de YouTube
- Selecciona formato (MP4, MKV, etc.)
- Los videos se guardan en `Downloads/DarKlinca_YouTube`
- **Requiere PRO**: Acceso a todos los formatos

### 🎵 Music Downloader
- Pega el enlace de YouTube o cualquier video con audio
- Descarga automáticamente como MP3
- Los audios se guardan en `Downloads/DarKlinca_Music`
- Incluye metadatos automáticos

### 🎬 Video Player
- Reproduce videos y música descargados
- Visualizador de ondas en tiempo real
- Controles de reproducción (play, pausa, volumen)
- Barra de progreso interactiva

### 🔐 Premium/PRO System
- **Activar licencia**: Clic en "🔐 Activar"
- **Ingresa tu clave de licencia**: KeyAuth validated
- **Desbloquea funciones**:
  - Descarga de YouTube sin limitaciones
  - Búsqueda Chrome avanzada
  - Optimización de sistema prioritaria
  - Soporte prioritario
- **Ver estado**: Muestra usuario, fecha de expiración y estado PRO

## Estructura del Proyecto

```
proyecto_desktop/
├── src/
│   ├── main.py                      # Aplicación principal (1996 líneas)
│   ├── buttons.py                   # Componentes de botones personalizados
│   ├── particles.py                 # Sistema de partículas animadas
│   ├── launcher.py                  # Gestor de juegos
│   ├── optimizer.py                 # Optimizador de sistema
│   ├── searcher.py                  # Módulo de búsqueda web
│   ├── auto_searcher.py             # Búsqueda automática y tendencias
│   ├── chrome_driver.py             # Búsqueda profunda con Selenium
│   ├── youtube_downloader.py        # Descargador de videos YouTube
│   ├── music_downloader.py          # Descargador de música (MP3)
│   ├── video_player.py              # Reproductor multimedia
│   ├── keyauth.py                   # Integración KeyAuth (18.85 KB)
│   ├── keyauth_validator.py         # Validador de licencias
│   ├── security.py                  # Sistema de seguridad y protección
│   ├── dependencies.py              # Gestor de dependencias
│   ├── ensure_ffplay.py             # Gestor de FFmpeg
│   ├── themes.py                    # Estilos y temas
│   ├── build_secure.py              # Builder con ofuscación
│   ├── games_config.json            # Configuración de juegos
│   └── requirements.txt             # Dependencias del proyecto
├── assets/
│   ├── DarKlinca_services.ico       # Icono de aplicación
│   └── DarKlinca_services.png       # Logo
├── dist/                            # Ejecutables compilados
└── README.md                        # Esta documentación
```

## Configuración de Licencias y Seguridad

### Sistema de Autenticación Premium
La aplicación utiliza **KeyAuth** para gestionar licencias premium:

1. **Registrar una aplicación**: Crea una aplicación en [KeyAuth Dashboard](https://keyauth.win)
2. **Obtener credenciales**: 
   - App Name
   - Owner ID
   - Version
3. **Configurar en `main.py`**: Las credenciales están integradas en el código
4. **Generar claves**: Crea claves de licencia en el dashboard de KeyAuth
5. **Activar en la app**: Usa el botón "🔐 Activar" e ingresa la clave

### Seguridad
La aplicación incluye:
- **Protección anti-dump**: Previene extracción de código en memoria
- **Ofuscación**: El código está ofuscado en compilación
- **Encriptación**: Credenciales encriptadas con PyCryptodome
- **Variables de entorno**: Soporta claves API por entorno

### Variables de Entorno (Opcional)
```bash
# Windows CMD
set KEYAUTH_NAME=tu_app_name
set KEYAUTH_OWNER_ID=tu_owner_id
set KEYAUTH_VERSION=1.0

# Windows PowerShell
$env:KEYAUTH_NAME="tu_app_name"
$env:KEYAUTH_OWNER_ID="tu_owner_id"
$env:KEYAUTH_VERSION="1.0"

# Linux/macOS
export KEYAUTH_NAME="tu_app_name"
export KEYAUTH_OWNER_ID="tu_owner_id"
export KEYAUTH_VERSION="1.0"
```

## Almacenamiento Local

- **games_config.json**: Configuración y lista de juegos del usuario
- **DarKlinca_YouTube**: Carpeta de descargas de videos (Downloads/)
- **DarKlinca_Music**: Carpeta de descargas de música (Downloads/)
- **Caché local**: Datos de búsqueda y sesiones

## Características Avanzadas

### 🔐 Protección de Código
- **Anti-dump memory**: Previene dumping de código en memoria
- **Ofuscación dinámmica**: Código ofuscado en compilación
- **Hash validation**: Verificación de integridad de módulos
- **Security Manager**: Gestor de seguridad integrado

### 🎨 Interfaz Visual
- **Partículas animadas**: Efecto visual de fondo dinámico
- **Tema oscuro premium**: Interfaz con gradientes y colores cuidados
- **Botones animados**: Hover effects y transiciones suaves
- **Seguimiento del ratón**: Panel que sigue el cursor del usuario

### ⚡ Rendimiento
- **Threading**: Operaciones en hilos separados para no bloquear UI
- **Caché inteligente**: Optimización de búsquedas y resultados
- **Gestor de dependencias**: Instalación automática de requisitos

## Seguridad

⚠️ **Importantes consideraciones de seguridad**:
- Nunca comitees claves API o información sensible al repositorio
- Utiliza variables de entorno para todas las credenciales
- Las claves KeyAuth están protegidas con encriptación
- El código incluye protección anti-dump y anti-debugging
- Valida siempre las claves de licencia antes de usar

## Licencia

Este proyecto está bajo licencia MIT. Ver archivo `LICENSE` para más detalles.

## Resolución de Problemas

### La aplicación no inicia
- Verifica que Python 3.8+ esté instalado
- Ejecuta: `pip install -r requirements.txt` desde la carpeta `read/`
- Comprueba que FFmpeg está disponible

### Errores de descarga de YouTube
- Verifica tu conexión a internet
- Asegúrate de tener permisos de escritura en Downloads
- Comprueba que yt-dlp está actualizado

### Licencia no se valida
- Verifica la clave KeyAuth es válida
- Comprueba tu conexión internet (necesaria para validación)
- Revisa que no haya expirado la licencia

### Búsqueda Chrome no funciona
- Descarga ChromeDriver compatible con tu versión de Chrome
- Verifica que Chrome está instalado
- Consulta el gestor de dependencias

## Desarrollo y Compilación

### Ejecutar en desarrollo
```bash
cd src/
python main.py
```

### Compilar a ejecutable
```bash
cd src/
python build_secure.py
```

Esto genera un ejecutable ofuscado y protegido en `dist/`

## Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## Autor

**DarkLink Services** - Soluciones de productividad y gaming  
Aplicación moderna con enfoque en seguridad, multimedia y optimización

## Soporte

Para reportar problemas o sugerencias:
- Abre un [Issue](https://github.com/tu-usuario/proyecto_desktop/issues)
- Contacta a través de la pestaña "💬 Contacto" en la app
- Email: support@darklinkservices.com

## Roadmap

Características planeadas:
- [ ] Soporte para más plataformas (Linux, macOS)
- [ ] Sistema de plugins
- [ ] Integración con Discord Rich Presence
- [ ] Descarga de torrents integrada
- [ ] Grabación de pantalla
- [ ] Editor de videos ligero
- [ ] Chat y comunidad integrados

## Changelog

### v1.0 (Actual)
- ✅ Game Launcher completo
- ✅ System Optimizer avanzado
- ✅ Web Search y Chrome Deep Search
- ✅ YouTube Downloader con múltiples formatos
- ✅ Music Downloader (MP3)
- ✅ Video Player con visualizador de ondas
- ✅ Sistema KeyAuth Premium
- ✅ Interfaz con partículas animadas
- ✅ Protección de código y anti-dump
- ✅ Build seguro con ofuscación
# DarKlincaservicesgamingpack
