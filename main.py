import sys
import math
import os
import random
import requests
import json
import datetime
import re
import time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QTabWidget,
    QProgressBar, QFileDialog, QMessageBox, QTextEdit, QScrollArea, QInputDialog, QDialog, QPushButton, QCheckBox, QSpinBox, QFrame, QComboBox, QStackedWidget
)
from PyQt6.QtCore import Qt, QTimer, QPoint, QEvent, QPropertyAnimation, QEasingCurve, QRect, QThread, pyqtSignal, QSize, QUrl, QProcess
from PyQt6.QtGui import QColor, QPainter, QFont, QLinearGradient, QPixmap, QMovie, QIcon



from particles import BackgroundParticles, Particle
from launcher import GameLauncher
from optimizer import PCOptimizerThread, GameOptimizerThread
from searcher import SearchThread
from auto_searcher import AutoSearcherThread
from buttons import DarkLinkButton, CompactDarkLinkButton
from themes import DARK_STYLESHEET_DARKLINK, LIGHT_STYLESHEET_DARKLINK, TITLE_STYLE, STATS_STYLE
from dependencies import (
    check_and_install_dependencies, install_packages, get_missing_packages_message,
    install_chromedriver, get_chrome_version
)
from keyauth_validator import KeyAuthValidator
from youtube_downloader import YouTubeDownloadThread
from music_downloader import MusicDownloadThread
from video_player import VideoPlayerWidget
from ensure_ffplay import ensure_ffplay_available
from ai_chatbot import create_ai_tab
from discord_embed import create_discord_tab
from translations import TRANSLATIONS, LANGUAGE_NAMES, get_text
from bs4 import BeautifulSoup
from chrome_driver import ChromeSearchThread, ChromeDeepSearchThread


def fetch_with_fallback(url, headers=None, timeout=12):
    headers = headers or {}
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        if response.status_code == 200:
            return response
    except Exception:
        response = None
    fallback_url = f"https://r.jina.ai/{url}"
    try:
        fallback_response = requests.get(fallback_url, headers=headers, timeout=timeout)
        return fallback_response
    except Exception:
        return response


def resource_path(relative_path):
    """Obtiene la ruta absoluta a un recurso, funciona tanto en desarrollo como compilado."""
    try:
        # PyInstaller crea una carpeta temporal y almacena la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Si no está compilado, usa la ruta del archivo actual
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(base_path, relative_path)


def get_asset_path(filename):
    """Obtiene la ruta a un archivo en la carpeta assets."""
    # Lista de rutas posibles a verificar
    possible_paths = []
    
    # Si está compilado con PyInstaller
    try:
        base_path = sys._MEIPASS
        # Intentar en assets/
        possible_paths.append(os.path.join(base_path, 'assets', filename))
        # Intentar en la raíz de _MEIPASS
        possible_paths.append(os.path.join(base_path, filename))
    except AttributeError:
        # No está compilado, modo desarrollo
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # En src/
        possible_paths.append(os.path.join(base_dir, filename))
        # En assets/ (carpeta padre)
        possible_paths.append(os.path.join(os.path.dirname(base_dir), 'assets', filename))
        # En la raíz del proyecto
        possible_paths.append(os.path.join(os.path.dirname(base_dir), filename))
    
    # Buscar el primer archivo que exista
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    # Si no se encuentra, devolver la primera ruta esperada (para que el error sea claro)
    return possible_paths[0] if possible_paths else filename


def get_gif_path():
    """Obtiene la ruta al archivo GIF."""
    gif_filename = 'DarKlinca.gif'
    possible_paths = []
    
    # Si está compilado con PyInstaller
    try:
        base_path = sys._MEIPASS
        # Intentar en assets/
        possible_paths.append(os.path.join(base_path, 'assets', gif_filename))
        # Intentar en la raíz de _MEIPASS
        possible_paths.append(os.path.join(base_path, gif_filename))
    except AttributeError:
        # No está compilado, modo desarrollo
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # En la raíz del proyecto (carpeta padre)
        possible_paths.append(os.path.join(os.path.dirname(base_dir), gif_filename))
        # En src/
        possible_paths.append(os.path.join(base_dir, gif_filename))
        # En assets/
        possible_paths.append(os.path.join(os.path.dirname(base_dir), 'assets', gif_filename))
    
    # Buscar el primer archivo que exista
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    # Si no se encuentra, devolver la primera ruta esperada
    return possible_paths[0] if possible_paths else gif_filename


class GameSearchThread(QThread):
    results_ready = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, launcher, game_name):
        super().__init__()
        self.launcher = launcher
        self.game_name = game_name
        self._is_cancelled = False
    
    def cancel(self):
        self._is_cancelled = True
    
    def run(self):
        try:
            if self._is_cancelled:
                return
            results = self.launcher.search_exe_files(self.game_name)
            if not self._is_cancelled:
                self.results_ready.emit(results)
        except Exception as e:
            if not self._is_cancelled:
                self.error_occurred.emit(f"Error en búsqueda: {str(e)}")
                self.results_ready.emit([])


class InstagramScraperThread(QThread):
    result_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, username: str):
        super().__init__()
        self.username = username
    
    def run(self):
        try:
            import instaloader
        except ImportError:
            self.error_occurred.emit("__missing_instaloader__")
            return
        
        try:
            loader = instaloader.Instaloader(
                download_pictures=False,
                download_videos=False,
                download_video_thumbnails=False,
                download_geotags=False,
                save_metadata=False,
                compress_json=False,
                max_connection_attempts=1,
            )
            profile = instaloader.Profile.from_username(loader.context, self.username)
            data = {
                "username": profile.username,
                "full_name": profile.full_name,
                "followers": profile.followers,
                "following": profile.followees,
                "posts": profile.mediacount,
                "biography": profile.biography or "",
                "external_url": profile.external_url or "",
                "profile_pic_url": str(profile.profile_pic_url) if getattr(profile, "profile_pic_url", None) else "",
            }
            self.result_ready.emit(data)
        except instaloader.exceptions.ProfileNotExistsException:
            self.error_occurred.emit("__profile_not_found__")
        except instaloader.exceptions.PrivateProfileNotFollowedException:
            self.error_occurred.emit("__profile_private__")
        except Exception as e:
            self.error_occurred.emit(str(e))


class TwitterScraperThread(QThread):
    result_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, username: str):
        super().__init__()
        self.username = username
    
    def run(self):
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
            def attempt_fetch(handle):
                api_url = f"https://cdn.syndication.twimg.com/widgets/followbutton/info.json?screen_names={handle}"
                resp = fetch_with_fallback(api_url, headers=headers, timeout=12)
                if resp and resp.status_code == 200:
                    data = resp.json()
                    if data:
                        return data[0]
                return None
            
            user = attempt_fetch(self.username)
            if not user:
                time.sleep(0.5)
                user = attempt_fetch(self.username.lower())
            if not user:
                time.sleep(0.5)
                user = attempt_fetch(self.username.upper())
            if not user:
                self.error_occurred.emit("__profile_not_found__")
                return
            
            tweets = []
            try:
                timeline = fetch_with_fallback(f"https://twitter.com/{self.username}", headers=headers, timeout=12)
                if timeline and timeline.status_code == 200:
                    soup = BeautifulSoup(timeline.text, "html.parser")
                    for p in soup.select("article div[data-testid='tweetText']"):
                        text = p.get_text(separator=" ").strip()
                        if text:
                            tweets.append({"content": text})
                        if len(tweets) >= 5:
                            break
            except Exception:
                pass
            
            data = {
                "username": user.get("screen_name"),
                "displayname": user.get("name"),
                "followersCount": user.get("followers_count"),
                "friendsCount": user.get("friends_count"),
                "statusesCount": user.get("statuses_count"),
                "favoritesCount": user.get("favourites_count"),
                "profileImageUrl": user.get("profile_image_url_https"),
                "description": user.get("description"),
                "location": user.get("location"),
                "verified": user.get("verified", False),
                "created": user.get("created_at"),
                "tweets": tweets,
            }
            self.result_ready.emit(data)
        except Exception as e:
            self.error_occurred.emit(str(e))


class TikTokScraperThread(QThread):
    result_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, username: str):
        super().__init__()
        self.username = username
    
    def run(self):
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
            
            # Primer intento: API pública de tikwm.com
            try:
                api_resp = requests.get(
                    f"https://www.tikwm.com/api/user/info/?unique_id={self.username}",
                    headers=headers,
                    timeout=12
                )
                if api_resp.status_code == 200:
                    api_json = api_resp.json()
                    api_data = api_json.get("data") or {}
                    user_info = api_data.get("user")
                    stats_info = api_data.get("stats")
                    if user_info and stats_info:
                        data = {
                            "uniqueId": user_info.get("unique_id"),
                            "nickname": user_info.get("nickname"),
                            "signature": user_info.get("signature"),
                            "avatarLarger": user_info.get("avatar"),
                            "followers": stats_info.get("followerCount"),
                            "following": stats_info.get("followingCount"),
                            "likes": stats_info.get("heartCount"),
                            "videos": stats_info.get("videoCount"),
                            "diggCount": stats_info.get("diggCount"),
                            "bioLink": (user_info.get("bio_link") or {}).get("link"),
                            "shareDesc": api_data.get("share_desc"),
                        }
                        self.result_ready.emit(data)
                        return
            except Exception:
                pass
            
            # Fallback: scraping HTML directo
            url = f"https://www.tiktok.com/@{self.username}"
            response = fetch_with_fallback(url, headers=headers, timeout=15)
            if not response or response.status_code != 200:
                status = response.status_code if response else "error"
                self.error_occurred.emit(f"HTTP {status}")
                return
            
            match = re.search(r'<script id="SIGI_STATE" type="application/json">(.*?)</script>', response.text)
            state = None
            user_obj = {}
            stats_obj = {}
            share_desc = ""
            if match:
                state = json.loads(match.group(1))
                user_module = state.get("UserModule", {})
                users = user_module.get("users", {})
                stats = user_module.get("stats", {})
                for item in users.values():
                    if item.get("uniqueId", "").lower() == self.username.lower():
                        user_obj = item
                        break
                if not user_obj and users:
                    user_obj = list(users.values())[0]
                if user_obj:
                    user_id = user_obj.get("id") or user_obj.get("uid")
                    stats_obj = stats.get(user_id, {})
                share_meta = state.get("SEOState", {}).get("metaParams", {}).get("shareMeta", {})
                share_desc = share_meta.get("desc") if share_meta else ""
            else:
                match_next = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', response.text)
                if not match_next:
                    self.error_occurred.emit("__profile_not_found__")
                    return
                next_data = json.loads(match_next.group(1))
                user_info = next_data.get("props", {}).get("pageProps", {}).get("userInfo", {})
                user_obj = user_info.get("user", {})
                stats_obj = user_info.get("stats", {})
                share_desc = user_info.get("shareMeta", {}).get("desc", "")
            
            if not user_obj:
                self.error_occurred.emit("__profile_not_found__")
                return
            
            data = {
                "uniqueId": user_obj.get("uniqueId"),
                "nickname": user_obj.get("nickname"),
                "signature": user_obj.get("signature"),
                "avatarLarger": user_obj.get("avatarLarger"),
                "followers": stats_obj.get("followerCount"),
                "following": stats_obj.get("followingCount"),
                "likes": stats_obj.get("heartCount"),
                "videos": stats_obj.get("videoCount"),
                "diggCount": stats_obj.get("diggCount"),
                "bioLink": (user_obj.get("bioLink") or {}).get("link"),
                "shareDesc": share_desc,
            }
            self.result_ready.emit(data)
        except Exception as e:
            self.error_occurred.emit(str(e))


class ThreadsScraperThread(QThread):
    result_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, username: str):
        super().__init__()
        self.username = username

    def run(self):
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
            url = f"https://www.threads.net/@{self.username}"
            response = fetch_with_fallback(url, headers=headers, timeout=15)
            if not response or response.status_code != 200:
                status = response.status_code if response else "error"
                self.error_occurred.emit(f"HTTP {status}")
                return

            soup = BeautifulSoup(response.text, "html.parser")
            title = (soup.find("meta", {"property": "og:title"}) or {}).get("content", "")
            description = (soup.find("meta", {"property": "og:description"}) or {}).get("content", "")
            image = (soup.find("meta", {"property": "og:image"}) or {}).get("content", "")
            canonical = (soup.find("link", {"rel": "canonical"}) or {}).get("href", "")
            
            if not title and not description:
                self.error_occurred.emit("__profile_not_found__")
                return
            
            data = {
                "title": title,
                "description": description,
                "image": image,
                "canonical": canonical or url,
                "url": url,
            }
            self.result_ready.emit(data)
        except Exception as e:
            self.error_occurred.emit(str(e))


class LicenseVerificationThread(QThread):
    license_invalid = pyqtSignal()

    def __init__(self, keyauth_validator):
        super().__init__()
        self.keyauth_validator = keyauth_validator
        self.running = True

    def run(self):
        while self.running:
            try:
                if self.keyauth_validator.username and self.keyauth_validator.keyauth_api:
                    try:
                        # Check if any subscription has expired
                        if self.keyauth_validator.user_data and hasattr(self.keyauth_validator.user_data, 'subscriptions'):
                            subs = self.keyauth_validator.user_data.subscriptions
                            if subs:
                                expired = False
                                for sub in subs:
                                    timeleft = sub.get("timeleft", 0)
                                    if timeleft <= 0:
                                        expired = True
                                        break
                                if expired:
                                    self.license_invalid.emit()
                                    break

                        # Also check online validity
                        is_valid = self.keyauth_validator.keyauth_api.check()
                        if not is_valid:
                            self.license_invalid.emit()
                            break
                    except Exception as e:
                        error_msg = str(e).lower()
                        if "no subscription found" in error_msg:
                            self.license_invalid.emit()
                            break
                        # For other errors, continue checking
                time.sleep(10)
            except Exception:
                time.sleep(10)

    def stop(self):
        self.running = False


class DarkLinkApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔗 DarKlinca Services v2")
        self.setGeometry(150, 100, 900, 800)
        self.setWindowOpacity(0.99)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.launcher = GameLauncher()
        self.particles = BackgroundParticles()
        self.particles.resize(900, 800)

        self.mouse_pos = QPoint()
        self.base_pos = self.pos()
        self.current_pos = self.pos()
        self.dragging = False
        self.drag_offset = QPoint()
        self.follow_timer = QTimer()
        self.follow_timer.timeout.connect(self.follow_mouse)
        self.follow_timer.start(16)

        self.keyauth_validator = KeyAuthValidator(
            app_name="desktop app",
            owner_id="cStTk14L7V",
            version="1.0"
        )
        self.keyauth_validator.status_changed.connect(self.on_license_status_changed)
        self.keyauth_validator.license_expired_signal.connect(self.on_license_expired) # Conectar nueva señal

        self.license_verification_thread = None

        self.is_pro = False
        self.buttons_list = []
        self.youtube_folder = os.path.join(os.path.expanduser("~"), "Downloads", "DarKlinca_YouTube")
        self.music_folder = os.path.join(os.path.expanduser("~"), "Downloads", "DarKlinca_Music")
        self.menu_hidden = False
        self.instagram_thread = None
        self.twitter_thread = None
        self.tiktok_thread = None
        self.threads_thread = None
        self.invidious_thread = None
        self.current_language = "es"
        self.current_theme = "dark"

        self.init_ui()
        self.setStyleSheet(DARK_STYLESHEET_DARKLINK)

        ensure_ffplay_available()

        self.validate_local_license()
        self.keyauth_validator.start()

    def init_ui(self):
        # Widget contenedor principal
        container = QWidget()
        container_layout = QVBoxLayout()
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        
        self.central_widget = QWidget()
        self.central_widget.setStyleSheet("""
            QWidget {
                background-color: rgba(15, 20, 35, 240);
                border-radius: 12px;
            }
        """)
        container_layout.addWidget(self.central_widget)
        
        container.setLayout(container_layout)
        self.setCentralWidget(container)
        
        # Agregar partículas como widget superpuesto (encima del contenido)
        self.particles.setParent(container)
        self.particles.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.particles.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.particles.raise_()  # Traer al frente para que se vea
        self.particles.show()
        
        # Actualizar geometría de partículas después de mostrar
        QTimer.singleShot(100, lambda: self.update_particles_geometry())

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(8, 8, 8, 8)
        self.content_layout.setSpacing(8)

        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(8)
        readme_btn = QPushButton(get_text("readme_btn", self.current_language))
        readme_btn.setMinimumSize(100, 24)
        readme_btn.setMaximumSize(100, 24)
        # Estilo neutro (no galáctico) para el botón README
        readme_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(30, 40, 60, 200);
                color: #eaf2ff;
                border: 1px solid rgba(106, 125, 232, 0.5);
                border-radius: 6px;
                padding: 6px 10px;
                font-weight: 600;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: rgba(45, 60, 90, 220);
                border: 1px solid rgba(125, 150, 255, 0.8);
            }
            QPushButton:pressed {
                background-color: rgba(35, 50, 75, 220);
            }
        """)
        readme_btn.clicked.connect(self.show_readme)
        top_layout.addWidget(readme_btn)
        # Guardar referencia para actualizar estilo según tema
        self.readme_btn_ref = readme_btn
        self.license_widget = self.create_license_widget()
        top_layout.addWidget(self.license_widget)
        # Conmutador Día/Noche
        self.theme_toggle_btn = CompactDarkLinkButton("🌙")
        self.theme_toggle_btn.setToolTip("Cambiar tema Día/Noche")
        self.theme_toggle_btn.clicked.connect(self.toggle_theme)
        self.buttons_list.append(self.theme_toggle_btn)
        top_layout.addWidget(self.theme_toggle_btn)
        
        # Botón para activar/desactivar nieve
        self.snow_toggle_btn = CompactDarkLinkButton("❄️")
        self.snow_toggle_btn.setToolTip("Activar/Desactivar nieve")
        self.snow_toggle_btn.clicked.connect(self.toggle_snow)
        self.buttons_list.append(self.snow_toggle_btn)
        top_layout.addWidget(self.snow_toggle_btn)
        
        top_layout.addStretch()
        
        self.version_label = QLabel("v0.2")
        self.version_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 11px; padding-right: 12px;")
        top_layout.addWidget(self.version_label)
        
        self.language_combo = QComboBox()
        self.language_combo.setStyleSheet("""
            QComboBox {
                background-color: rgba(30, 40, 60, 200);
                color: #00ff88;
                border: 1px solid #00ff88;
                border-radius: 4px;
                padding: 4px;
                font-size: 11px;
                min-width: 100px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: transparent;
            }
            QComboBox QAbstractItemView {
                background-color: rgba(30, 40, 60, 200);
                color: #00ff88;
                selection-background-color: #00ff88;
                selection-color: #222;
            }
        """)
        for lang_code, lang_name in LANGUAGE_NAMES.items():
            self.language_combo.addItem(lang_name, lang_code)
        self.language_combo.setCurrentIndex(list(LANGUAGE_NAMES.keys()).index(self.current_language))
        self.language_combo.currentIndexChanged.connect(self.change_language)
        top_layout.addWidget(self.language_combo)
        
        self.content_layout.addLayout(top_layout)

        header_layout = QVBoxLayout()
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(0)
        logo = QLabel()
        logo_path = get_asset_path("DarKlinca_services.png")
        if not os.path.exists(logo_path):
            # Debug: imprimir información si no se encuentra
            try:
                debug_info = f"Logo no encontrado. Buscado en: {logo_path}"
                if hasattr(sys, '_MEIPASS'):
                    debug_info += f" | _MEIPASS: {sys._MEIPASS}"
                print(debug_info)
            except:
                pass
        pixmap = QPixmap(logo_path)
        scaled_pixmap = pixmap.scaledToHeight(120, Qt.TransformationMode.SmoothTransformation)
        logo.setPixmap(scaled_pixmap)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(logo)
        self.content_layout.addLayout(header_layout)

        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(106, 125, 232, 0.3);
                background-color: rgba(15, 20, 30, 200);
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: rgba(20, 25, 35, 200);
                color: #ffffff;
                border: 1px solid rgba(106, 125, 232, 0.3);
                padding: 10px 20px;
                margin-right: 2px;
                font-size: 13px;
                font-weight: 500;
                min-height: 35px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background-color: rgba(0, 255, 136, 0.2);
                color: #00ff88;
                border-bottom: 2px solid #00ff88;
            }
            QTabBar::tab:hover {
                background-color: rgba(106, 125, 232, 0.2);
            }
        """)
        self.ai_tab_index = tabs.addTab(create_ai_tab(self.current_language), get_text("ai_tab", self.current_language))
        self.games_tab_index = tabs.addTab(self.create_launcher_tab(), get_text("games_tab", self.current_language))
        self.optimizer_tab_index = tabs.addTab(self.create_optimizer_tab(), get_text("system_tab", self.current_language))
        self.discord_tab_index = tabs.addTab(create_discord_tab(self.current_language, self.is_pro), get_text("discord_tab", self.current_language))
        self.searcher_tab_index = tabs.addTab(self.create_searcher_tab(), get_text("search_tab", self.current_language))
        self.chrome_tab_index = tabs.addTab(self.create_chrome_tab(), get_text("chrome_tab", self.current_language))
        self.youtube_tab_index = tabs.addTab(self.create_youtube_tab(), get_text("youtube_tab", self.current_language))
        self.music_tab_index = tabs.addTab(self.create_music_tab(), get_text("music_tab", self.current_language))
        self.tools_tab_index = tabs.addTab(self.create_tools_tab(), get_text("tools_tab", self.current_language))
        self.tracker_tab_index = tabs.addTab(self.create_tracker_tab(), get_text("tracker_tab", self.current_language))
        self.contact_tab_index = tabs.addTab(self.create_contact_tab(), get_text("contact_tab", self.current_language))

        tabs.setIconSize(QSize(24, 24))
        tabs.setTabIcon(self.youtube_tab_index, QIcon(get_asset_path("youtube.ico")))
        tabs.setTabIcon(self.discord_tab_index, QIcon(get_asset_path("discord.ico")))
        tabs.setTabIcon(self.chrome_tab_index, QIcon(get_asset_path("chrome.gif")))

        self.tabs_widget = tabs
        self.readme_btn_ref = readme_btn
        self.content_layout.addWidget(tabs)
        
        self.content_widget.setLayout(self.content_layout)
        main_layout.addWidget(self.content_widget)
        
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(0)
        footer_layout.addStretch()
        self.menu_indicator = QLabel(get_text("hide_menu", self.current_language))
        self.menu_indicator.setStyleSheet("color: #00ff88; font-size: 10px; padding: 4px;")
        footer_layout.addWidget(self.menu_indicator)
        main_layout.addLayout(footer_layout)
        
        self.central_widget.setLayout(main_layout)

        self.set_buttons_enabled(False)
        self.set_tabs_enabled(False)
    
    def update_particles_geometry(self):
        """Actualizar la geometría de las partículas cuando cambia el tamaño"""
        if hasattr(self, 'particles') and self.particles:
            container = self.centralWidget()
            if container:
                self.particles.setGeometry(0, 0, container.width(), container.height())
    
    def resizeEvent(self, event):
        """Manejar el cambio de tamaño de la ventana"""
        super().resizeEvent(event)
        self.update_particles_geometry()
    
    def toggle_theme(self):
        """Conmutar entre tema oscuro y claro, y actualizar botones galácticos."""
        if self.current_theme == "dark":
            self.current_theme = "light"
            self.setStyleSheet(LIGHT_STYLESHEET_DARKLINK)
            if hasattr(self, "central_widget") and self.central_widget:
                self.central_widget.setStyleSheet("""
                    QWidget {
                        background-color: rgba(255, 255, 255, 230);
                        border-radius: 12px;
                    }
                """)
            if hasattr(self, "theme_toggle_btn"):
                self.theme_toggle_btn.setText("☀️")
            # actualizar estilos top (no galácticos)
            self.apply_top_buttons_style()
        else:
            self.current_theme = "dark"
            self.setStyleSheet(DARK_STYLESHEET_DARKLINK)
            if hasattr(self, "central_widget") and self.central_widget:
                self.central_widget.setStyleSheet("""
                    QWidget {
                        background-color: rgba(15, 20, 35, 240);
                        border-radius: 12px;
                    }
                """)
            if hasattr(self, "theme_toggle_btn"):
                self.theme_toggle_btn.setText("🌙")
            # actualizar estilos top (no galácticos)
            self.apply_top_buttons_style()
        # Actualizar todos los DarkLinkButton registrados
        for btn in self.buttons_list:
            if hasattr(btn, "set_mode"):
                btn.set_mode(self.current_theme)
    
    def toggle_snow(self):
        """Activar/desactivar la nieve"""
        if hasattr(self, 'particles'):
            self.particles.snow_active = not self.particles.snow_active
            if self.particles.snow_active:
                self.particles.occasional_snow_active = True
                self.particles.schedule_occasional_snow()
                if len(self.particles.particles) < 50:
                    for _ in range(10):
                        x = random.randint(0, max(self.width(), 900))
                        y = random.randint(-100, -50)
                        vx = random.uniform(-0.08, 0.08)
                        vy = random.uniform(0.5, 0.8)
                        color = QColor(200, 220, 255, 180)
                        size = random.randint(4, 10)
                        lifetime = random.randint(300, 600)
                        self.particles.particles.append(Particle(x, y, vx, vy, color, size, lifetime, is_snowflake=True))
            else:
                self.particles.occasional_snow_active = False
                self.particles.occasional_snow_timer.stop()
                self.particles.particles.clear()
    
    def apply_top_buttons_style(self):
        """Forzar estilo neutro a botones de la barra superior (README, licencia) según tema."""
        if getattr(self, "readme_btn_ref", None):
            if self.current_theme == "light":
                self.readme_btn_ref.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(230, 238, 255, 220);
                        color: #1f2a44;
                        border: 1px solid rgba(157, 193, 255, 0.9);
                        border-radius: 6px;
                        padding: 6px 10px;
                        font-weight: 600;
                        font-size: 10px;
                    }
                    QPushButton:hover {
                        background-color: rgba(210, 228, 255, 230);
                        border: 1px solid rgba(137, 173, 245, 0.9);
                    }
                    QPushButton:pressed {
                        background-color: rgba(200, 220, 250, 230);
                    }
                """)
            else:
                self.readme_btn_ref.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(30, 40, 60, 200);
                        color: #eaf2ff;
                        border: 1px solid rgba(106, 125, 232, 0.5);
                        border-radius: 6px;
                        padding: 6px 10px;
                        font-weight: 600;
                        font-size: 10px;
                    }
                    QPushButton:hover {
                        background-color: rgba(45, 60, 90, 220);
                        border: 1px solid rgba(125, 150, 255, 0.8);
                    }
                    QPushButton:pressed {
                        background-color: rgba(35, 50, 75, 220);
                    }
                """)
        if getattr(self, "auth_btn", None):
            if self.current_theme == "light":
                self.auth_btn.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(230, 238, 255, 220);
                        color: #1f2a44;
                        border: 1px solid rgba(157, 193, 255, 0.9);
                        border-radius: 6px;
                        padding: 6px 10px;
                        font-weight: 600;
                        font-size: 10px;
                    }
                    QPushButton:hover {
                        background-color: rgba(210, 228, 255, 230);
                        border: 1px solid rgba(137, 173, 245, 0.9);
                    }
                    QPushButton:pressed {
                        background-color: rgba(200, 220, 250, 230);
                    }
                """)
            else:
                self.auth_btn.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(30, 40, 60, 200);
                        color: #eaf2ff;
                        border: 1px solid rgba(106, 125, 232, 0.5);
                        border-radius: 6px;
                        padding: 6px 10px;
                        font-weight: 600;
                        font-size: 10px;
                    }
                    QPushButton:hover {
                        background-color: rgba(45, 60, 90, 220);
                        border: 1px solid rgba(125, 150, 255, 0.8);
                    }
                    QPushButton:pressed {
                        background-color: rgba(35, 50, 75, 220);
                    }
                """)
        if getattr(self, "theme_toggle_btn", None):
            if self.current_theme == "light":
                self.theme_toggle_btn.set_mode("light")
            else:
                self.theme_toggle_btn.set_mode("dark")
        if getattr(self, "snow_toggle_btn", None):
            if self.current_theme == "light":
                self.snow_toggle_btn.set_mode("light")
            else:
                self.snow_toggle_btn.set_mode("dark")
        if getattr(self, "version_label", None):
            if self.current_theme == "light":
                self.version_label.setStyleSheet("color: #1f2a44; font-weight: bold; font-size: 11px; padding-left: 8px;")
            else:
                self.version_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 11px; padding-left: 8px;")
    
    def create_tools_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        if not self.is_pro:
            label = QLabel(get_text("advanced_tools", self.current_language))
            label.setStyleSheet("color: #FFD700; font-weight: bold; font-size: 13px;")
            layout.addWidget(label)
            widget.setLayout(layout)
            return widget

        # Subpestañas internas
        tabs = QTabWidget()

        # Generador de contraseñas seguras
        pw_tab = QWidget()
        pw_layout = QVBoxLayout()
        pw_layout.setContentsMargins(8,8,8,8)
        pw_layout.setSpacing(8)
        pw_label = QLabel(get_text("password_generator", self.current_language))
        pw_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        pw_layout.addWidget(pw_label)

        pw_box = QFrame()
        pw_box.setFrameShape(QFrame.Shape.StyledPanel)
        pw_box.setStyleSheet("background-color: rgba(30,40,60,180); border-radius: 8px; border: 1px solid #00ff88;")
        box_layout = QVBoxLayout()
        box_layout.setContentsMargins(12,12,12,12)
        box_layout.setSpacing(10)

        pw_length = QSpinBox()
        pw_length.setRange(8, 64)
        pw_length.setValue(16)
        box_layout.addWidget(QLabel(get_text("password_length", self.current_language)))
        box_layout.addWidget(pw_length)
        pw_upper = QCheckBox(get_text("include_uppercase", self.current_language))
        pw_upper.setChecked(True)
        box_layout.addWidget(pw_upper)
        pw_lower = QCheckBox(get_text("include_lowercase", self.current_language))
        pw_lower.setChecked(True)
        box_layout.addWidget(pw_lower)
        pw_digits = QCheckBox(get_text("include_numbers", self.current_language))
        pw_digits.setChecked(True)
        box_layout.addWidget(pw_digits)
        pw_symbols = QCheckBox(get_text("include_symbols", self.current_language))
        pw_symbols.setChecked(True)
        box_layout.addWidget(pw_symbols)

        pw_btn = QPushButton(get_text("generate_password", self.current_language))
        pw_btn.setStyleSheet("background-color: #00ff88; color: #222; font-weight: bold; border-radius: 6px; padding: 8px;")
        box_layout.addWidget(pw_btn)

        result_layout = QHBoxLayout()
        pw_result = QLineEdit()
        pw_result.setReadOnly(True)
        pw_result.setStyleSheet("font-size: 15px; background: #222; color: #FFD700; border-radius: 6px; padding: 6px;")
        result_layout.addWidget(pw_result)
        copy_btn = QPushButton("📋")
        copy_btn.setToolTip(get_text("copy_password_tooltip", self.current_language))
        copy_btn.setFixedWidth(40)
        copy_btn.setStyleSheet("background: #222; color: #00ff88; font-size: 18px; border-radius: 6px;")
        result_layout.addWidget(copy_btn)
        box_layout.addLayout(result_layout)

        def generar_pw():
            import random, string
            chars = ""
            if pw_upper.isChecked(): chars += string.ascii_uppercase
            if pw_lower.isChecked(): chars += string.ascii_lowercase
            if pw_digits.isChecked(): chars += string.digits
            if pw_symbols.isChecked(): chars += "!@#$%^&*()-_=+[]{};:,.<>/?|"
            if not chars:
                pw_result.setText(get_text("select_at_least_one", self.current_language))
                return
            while True:
                password = ''.join(random.SystemRandom().choice(chars) for _ in range(pw_length.value()))
                valid = True
                if pw_upper.isChecked() and not any(c.isupper() for c in password): valid = False
                if pw_lower.isChecked() and not any(c.islower() for c in password): valid = False
                if pw_digits.isChecked() and not any(c.isdigit() for c in password): valid = False
                if pw_symbols.isChecked() and not any(c in "!@#$%^&*()-_=+[]{};:,.<>/?|" for c in password): valid = False
                if valid: break
            pw_result.setText(password)
        pw_btn.clicked.connect(generar_pw)

        def copiar_pw():
            pw_result.selectAll()
            pw_result.copy()
        copy_btn.clicked.connect(copiar_pw)

        pw_box.setLayout(box_layout)
        pw_layout.addWidget(pw_box)
        pw_tab.setLayout(pw_layout)
        tabs.addTab(pw_tab, get_text("pw_tab", self.current_language))

        rn_tab = QWidget()
        rn_layout = QVBoxLayout()
        rn_layout.setContentsMargins(8,8,8,8)
        rn_layout.setSpacing(8)
        rn_label = QLabel(get_text("bulk_renamer", self.current_language))
        rn_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        rn_layout.addWidget(rn_label)
        rn_btn = QPushButton(get_text("select_folder_rename", self.current_language))
        rn_layout.addWidget(rn_btn)
        def renombrar_archivos():
            folder = QFileDialog.getExistingDirectory(widget, get_text("select_dialog_folder", self.current_language))
            if not folder:
                return
            prefix, ok = QInputDialog.getText(widget, get_text("prefix_dialog_title", self.current_language), get_text("prefix_input", self.current_language))
            if not ok or not prefix:
                return
            import os
            count = 1
            for fname in os.listdir(folder):
                fpath = os.path.join(folder, fname)
                if os.path.isfile(fpath):
                    ext = os.path.splitext(fname)[1]
                    new_name = f"{prefix}_{count}{ext}"
                    os.rename(fpath, os.path.join(folder, new_name))
                    count += 1
        rn_btn.clicked.connect(renombrar_archivos)
        rn_tab.setLayout(rn_layout)
        tabs.addTab(rn_tab, get_text("renamer_tab", self.current_language))

        dl_tab = QWidget()
        dl_layout = QVBoxLayout()
        dl_layout.setContentsMargins(8,8,8,8)
        dl_layout.setSpacing(8)
        dl_label = QLabel(get_text("file_downloader", self.current_language))
        dl_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        dl_layout.addWidget(dl_label)
        url_input = QLineEdit()
        url_input.setPlaceholderText(get_text("paste_url", self.current_language))
        dl_layout.addWidget(url_input)
        dl_btn = QPushButton(get_text("download_file", self.current_language))
        dl_layout.addWidget(dl_btn)
        def descargar_archivo():
            import requests
            url = url_input.text().strip()
            if not url:
                return
            folder = QFileDialog.getExistingDirectory(widget, get_text("select_dialog_destination", self.current_language))
            if not folder:
                return
            fname = os.path.basename(url)
            try:
                r = requests.get(url, timeout=10)
                with open(os.path.join(folder, fname), "wb") as f:
                    f.write(r.content)
            except Exception:
                pass
        dl_btn.clicked.connect(descargar_archivo)
        dl_tab.setLayout(dl_layout)
        tabs.addTab(dl_tab, get_text("downloader_tab", self.current_language))

        fd_tab = QWidget()
        fd_layout = QVBoxLayout()
        fd_layout.setContentsMargins(8,8,8,8)
        fd_layout.setSpacing(8)
        fd_label = QLabel(get_text("folder_generator", self.current_language))
        fd_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        fd_layout.addWidget(fd_label)
        folder_btn = QPushButton(get_text("create_folders", self.current_language))
        fd_layout.addWidget(folder_btn)
        def crear_carpetas():
            folder = QFileDialog.getExistingDirectory(widget, get_text("select_dialog_destination", self.current_language))
            if not folder:
                return
            cantidad, ok = QInputDialog.getInt(widget, get_text("quantity_dialog_title", self.current_language), get_text("quantity_input", self.current_language), 5, 1, 1000)
            if not ok:
                return
            for i in range(1, cantidad+1):
                os.makedirs(os.path.join(folder, f"Carpeta_{i}"), exist_ok=True)
        folder_btn.clicked.connect(crear_carpetas)
        fd_tab.setLayout(fd_layout)
        tabs.addTab(fd_tab, get_text("folders_tab", self.current_language))

        sr_tab = QWidget()
        sr_layout = QVBoxLayout()
        sr_layout.setContentsMargins(8,8,8,8)
        sr_layout.setSpacing(8)
        sr_label = QLabel(get_text("script_runner", self.current_language))
        sr_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        sr_layout.addWidget(sr_label)
        runner_btn = QPushButton(get_text("select_and_run", self.current_language))
        sr_layout.addWidget(runner_btn)
        def ejecutar_scripts():
            import subprocess
            folder = QFileDialog.getExistingDirectory(widget, get_text("select_script_folder", self.current_language))
            if not folder:
                return
            for fname in os.listdir(folder):
                fpath = os.path.join(folder, fname)
                if fname.endswith(".bat"):
                    subprocess.Popen(fpath, shell=True)
                elif fname.endswith(".py"):
                    subprocess.Popen(["python", fpath])
        runner_btn.clicked.connect(ejecutar_scripts)
        sr_tab.setLayout(sr_layout)
        tabs.addTab(sr_tab, get_text("scripts_tab", self.current_language))

        cv_tab = QWidget()
        cv_layout = QVBoxLayout()
        cv_layout.setContentsMargins(8,8,8,8)
        cv_layout.setSpacing(8)
        conv_label = QLabel(get_text("unit_converter", self.current_language))
        conv_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        cv_layout.addWidget(conv_label)
        conv_input = QLineEdit()
        conv_input.setPlaceholderText(get_text("meters_placeholder", self.current_language))
        cv_layout.addWidget(conv_input)
        conv_result = QLabel("")
        conv_result.setStyleSheet("color: #FFD700; font-size: 11px;")
        cv_layout.addWidget(conv_result)
        def convertir():
            try:
                metros = float(conv_input.text().strip())
                pies = metros * 3.28084
                conv_result.setText(f"{metros} m = {pies:.2f} pies")
            except Exception:
                conv_result.setText(get_text("conversion_error", self.current_language))
        conv_input.returnPressed.connect(convertir)
        cv_tab.setLayout(cv_layout)
        tabs.addTab(cv_tab, get_text("converter_tab", self.current_language))

        fc_tab = QWidget()
        fc_layout = QVBoxLayout()
        fc_layout.setContentsMargins(8,8,8,8)
        fc_layout.setSpacing(8)
        fc_label = QLabel(get_text("file_converter", self.current_language))
        fc_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        fc_layout.addWidget(fc_label)

        fc_box = QFrame()
        fc_box.setFrameShape(QFrame.Shape.StyledPanel)
        fc_box.setStyleSheet("background-color: rgba(30,40,60,180); border-radius: 8px; border: 1px solid #00ff88;")
        fc_box_layout = QVBoxLayout()
        fc_box_layout.setContentsMargins(12,12,12,12)
        fc_box_layout.setSpacing(10)

        fc_file_label = QLabel(get_text("no_file_selected", self.current_language))
        fc_file_label.setStyleSheet("color: #FFD700;")
        fc_box_layout.addWidget(fc_file_label)

        fc_select_btn = QPushButton(get_text("select_file", self.current_language))
        fc_select_btn.setStyleSheet("background-color: #6B7DE8; color: white; font-weight: bold; border-radius: 6px; padding: 8px;")
        fc_box_layout.addWidget(fc_select_btn)

        fc_format_label = QLabel(get_text("output_format", self.current_language))
        fc_format_label.setStyleSheet("color: #ffffff;")
        fc_box_layout.addWidget(fc_format_label)

        fc_format_combo = QComboBox()
        fc_format_combo.addItems(["JPG", "PNG", "BMP", "GIF", "WEBP", "TIFF", "MP3", "WAV", "TXT", "PDF"])
        fc_box_layout.addWidget(fc_format_combo)

        fc_convert_btn = QPushButton(get_text("convert_btn", self.current_language))
        fc_convert_btn.setStyleSheet("background-color: #00ff88; color: #222; font-weight: bold; border-radius: 6px; padding: 8px;")
        fc_box_layout.addWidget(fc_convert_btn)

        fc_status = QLabel("")
        fc_status.setStyleSheet("color: #FFD700; font-size: 11px;")
        fc_box_layout.addWidget(fc_status)

        fc_file_path = ""

        def select_file():
            nonlocal fc_file_path
            fc_file_path = QFileDialog.getOpenFileName(widget, get_text("select_dialog_file", self.current_language))[0]
            if fc_file_path:
                fc_file_label.setText(f"Archivo: {os.path.basename(fc_file_path)}")
                fc_status.setText("")
            else:
                fc_file_label.setText(get_text("no_file_selected", self.current_language))

        def convert_file():
            nonlocal fc_file_path
            if not fc_file_path:
                fc_status.setText(get_text("select_file_first", self.current_language))
                return

            target_format = fc_format_combo.currentText().lower()
            try:
                from PIL import Image

                file_ext = os.path.splitext(fc_file_path)[1].lower()
                base_name = os.path.splitext(os.path.basename(fc_file_path))[0]
                output_folder = os.path.dirname(fc_file_path)
                output_path = os.path.join(output_folder, f"{base_name}.{target_format}")

                if target_format in ["jpg", "png", "bmp", "gif", "webp", "tiff"]:
                    if file_ext in [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tiff", ".ico"]:
                        img = Image.open(fc_file_path)
                        if target_format == "jpg" and img.mode in ("RGBA", "LA", "P"):
                            img = img.convert("RGB")
                        img.save(output_path)
                        fc_status.setText(get_text("conversion_success", self.current_language).format(format=target_format.upper(), file=os.path.basename(output_path)))
                    else:
                        fc_status.setText(get_text("unsupported_format", self.current_language))
                elif target_format in ["mp3", "wav"]:
                    fc_status.setText(get_text("audio_needs_deps", self.current_language))
                elif target_format == "txt":
                    if file_ext in [".txt", ".md", ".log", ".py", ".js", ".html", ".css"]:
                        with open(fc_file_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        with open(output_path, "w", encoding="utf-8") as f:
                            f.write(content)
                        fc_status.setText(get_text("conversion_success", self.current_language).format(format="TXT", file=os.path.basename(output_path)))
                    else:
                        fc_status.setText(get_text("unsupported_file_type", self.current_language))
                elif target_format == "pdf":
                    fc_status.setText(get_text("pdf_needs_deps", self.current_language))
                else:
                    fc_status.setText(get_text("unsupported_format", self.current_language))
            except Exception as e:
                fc_status.setText(get_text("conversion_error_msg", self.current_language).format(error=str(e)[:50]))

        fc_select_btn.clicked.connect(select_file)
        fc_convert_btn.clicked.connect(convert_file)

        fc_box.setLayout(fc_box_layout)
        fc_layout.addWidget(fc_box)
        fc_tab.setLayout(fc_layout)
        tabs.addTab(fc_tab, get_text("file_converter_tab", self.current_language))

        cl_tab = QWidget()
        cl_layout = QVBoxLayout()
        cl_layout.setContentsMargins(8,8,8,8)
        cl_layout.setSpacing(8)
        cl_label = QLabel(get_text("temp_cleaner", self.current_language))
        cl_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        cl_layout.addWidget(cl_label)

        cl_box = QFrame()
        cl_box.setFrameShape(QFrame.Shape.StyledPanel)
        cl_box.setStyleSheet("background-color: rgba(30,40,60,180); border-radius: 8px; border: 1px solid #00ff88;")
        cl_box_layout = QVBoxLayout()
        cl_box_layout.setContentsMargins(12,12,12,12)
        cl_box_layout.setSpacing(10)

        cl_info = QLabel(get_text("temp_warning", self.current_language))
        cl_info.setStyleSheet("color: #FFD700; font-size: 11px;")
        cl_box_layout.addWidget(cl_info)

        cl_clean_btn = QPushButton(get_text("clean_temp_btn", self.current_language))
        cl_clean_btn.setStyleSheet("background-color: #FF6B6B; color: white; font-weight: bold; border-radius: 6px; padding: 8px;")
        cl_box_layout.addWidget(cl_clean_btn)

        cl_status = QLabel("")
        cl_status.setStyleSheet("color: #FFD700; font-size: 11px;")
        cl_box_layout.addWidget(cl_status)

        def limpiar_temporales():
            try:
                import shutil
                temp_paths = [
                    os.path.expanduser("~\\AppData\\Local\\Temp"),
                    os.path.expanduser("~\\Windows\\Temp"),
                ]
                total_deleted = 0
                for temp_path in temp_paths:
                    if os.path.exists(temp_path):
                        try:
                            for filename in os.listdir(temp_path):
                                filepath = os.path.join(temp_path, filename)
                                try:
                                    if os.path.isfile(filepath):
                                        os.unlink(filepath)
                                        total_deleted += 1
                                    elif os.path.isdir(filepath):
                                        shutil.rmtree(filepath, ignore_errors=True)
                                except:
                                    pass
                        except:
                            pass
                cl_status.setText(get_text("cleaning_complete", self.current_language).format(count=total_deleted))
            except Exception as e:
                cl_status.setText(f"❌ Error: {str(e)[:40]}")

        cl_clean_btn.clicked.connect(limpiar_temporales)
        cl_box.setLayout(cl_box_layout)
        cl_layout.addWidget(cl_box)
        cl_tab.setLayout(cl_layout)
        tabs.addTab(cl_tab, get_text("cleaner_tab", self.current_language))

        dup_tab = QWidget()
        dup_layout = QVBoxLayout()
        dup_layout.setContentsMargins(8,8,8,8)
        dup_layout.setSpacing(8)
        dup_label = QLabel(get_text("dup_finder", self.current_language))
        dup_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        dup_layout.addWidget(dup_label)

        dup_box = QFrame()
        dup_box.setFrameShape(QFrame.Shape.StyledPanel)
        dup_box.setStyleSheet("background-color: rgba(30,40,60,180); border-radius: 8px; border: 1px solid #00ff88;")
        dup_box_layout = QVBoxLayout()
        dup_box_layout.setContentsMargins(12,12,12,12)
        dup_box_layout.setSpacing(10)

        dup_folder_label = QLabel(get_text("folder_none", self.current_language))
        dup_folder_label.setStyleSheet("color: #FFD700;")
        dup_box_layout.addWidget(dup_folder_label)

        dup_select_btn = QPushButton(get_text("select_folder_btn", self.current_language))
        dup_select_btn.setStyleSheet("background-color: #6B7DE8; color: white; font-weight: bold; border-radius: 6px; padding: 8px;")
        dup_box_layout.addWidget(dup_select_btn)

        dup_search_btn = QPushButton(get_text("search_duplicates", self.current_language))
        dup_search_btn.setStyleSheet("background-color: #00ff88; color: #222; font-weight: bold; border-radius: 6px; padding: 8px;")
        dup_box_layout.addWidget(dup_search_btn)

        dup_result = QLabel("")
        dup_result.setStyleSheet("color: #FFD700; font-size: 11px;")
        dup_box_layout.addWidget(dup_result)

        dup_folder_path = ""

        def select_dup_folder():
            nonlocal dup_folder_path
            dup_folder_path = QFileDialog.getExistingDirectory(widget, get_text("select_dialog_folder", self.current_language))
            if dup_folder_path:
                dup_folder_label.setText(get_text("folder_selected", self.current_language).format(folder=os.path.basename(dup_folder_path)))

        def buscar_duplicados():
            nonlocal dup_folder_path
            if not dup_folder_path:
                dup_result.setText(get_text("select_folder_first", self.current_language))
                return
            try:
                import hashlib
                files_dict = {}
                for root, dirs, files in os.walk(dup_folder_path):
                    for file in files:
                        filepath = os.path.join(root, file)
                        try:
                            with open(filepath, 'rb') as f:
                                file_hash = hashlib.md5(f.read()).hexdigest()
                            if file_hash not in files_dict:
                                files_dict[file_hash] = []
                            files_dict[file_hash].append(filepath)
                        except:
                            pass
                duplicados = {k: v for k, v in files_dict.items() if len(v) > 1}
                dup_result.setText(get_text("duplicates_found", self.current_language).format(count=len(duplicados)))
            except Exception as e:
                dup_result.setText(f"❌ Error: {str(e)[:40]}")

        dup_select_btn.clicked.connect(select_dup_folder)
        dup_search_btn.clicked.connect(buscar_duplicados)
        dup_box.setLayout(dup_box_layout)
        dup_layout.addWidget(dup_box)
        dup_tab.setLayout(dup_layout)
        tabs.addTab(dup_tab, get_text("dup_finder_tab", self.current_language))

        sys_tab = QWidget()
        sys_layout = QVBoxLayout()
        sys_layout.setContentsMargins(8,8,8,8)
        sys_layout.setSpacing(8)
        sys_label = QLabel(get_text("system_info", self.current_language))
        sys_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 13px;")
        sys_layout.addWidget(sys_label)

        sys_info_text = QTextEdit()
        sys_info_text.setReadOnly(True)
        sys_info_text.setStyleSheet("background-color: rgba(20,20,40,200); color: #00ff88; font-family: Courier;")
        sys_layout.addWidget(sys_info_text)

        sys_refresh_btn = QPushButton(get_text("refresh_btn", self.current_language))
        sys_refresh_btn.setStyleSheet("background-color: #00ff88; color: #222; font-weight: bold; border-radius: 6px; padding: 8px;")
        sys_layout.addWidget(sys_refresh_btn)

        def actualizar_sys_info():
            try:
                import psutil
                cpu_percent = psutil.cpu_percent(interval=1)
                ram = psutil.virtual_memory()
                disk = psutil.disk_usage('C:' if os.name == 'nt' else '/')
                info = f"""
╔════════════════════════════════════╗
║        INFORMACIÓN DEL SISTEMA      ║
╚════════════════════════════════════╝

🖥️  CPU:
   Uso: {cpu_percent}%

🧠 RAM:
   Total: {ram.total / (1024**3):.2f} GB
   Usado: {ram.used / (1024**3):.2f} GB
   Disponible: {ram.available / (1024**3):.2f} GB
   Uso: {ram.percent}%

💾 Disco C:
   Total: {disk.total / (1024**3):.2f} GB
   Usado: {disk.used / (1024**3):.2f} GB
   Libre: {disk.free / (1024**3):.2f} GB
   Uso: {disk.percent}%
"""
                sys_info_text.setText(info)
            except Exception as e:
                sys_info_text.setText(f"Error: {str(e)}")

        sys_refresh_btn.clicked.connect(actualizar_sys_info)
        sys_tab.setLayout(sys_layout)
        tabs.addTab(sys_tab, get_text("system_tab_name", self.current_language))

        layout.addWidget(tabs)
        widget.setLayout(layout)
        return widget
    
    def create_tracker_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)
        
        if not self.is_pro:
            # Si no es PRO, devolvemos un widget vacío para que la pestaña esté deshabilitada
            widget.setLayout(layout)
            return widget

        title = QLabel(get_text("tracker_tab", self.current_language))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 14px;
            margin-bottom: 10px;
        """)
        layout.addWidget(title)
        
        service_frame = QFrame()
        service_frame.setStyleSheet("""
            QFrame {
                border: 1px solid rgba(106, 125, 232, 0.35);
                border-radius: 10px;
                background-color: rgba(15, 20, 35, 180);
            }
        """)
        service_layout = QHBoxLayout(service_frame)
        service_layout.setSpacing(10)
        service_layout.setContentsMargins(12, 10, 12, 10)
        
        service_label = QLabel(get_text("tracker_service_label", self.current_language))
        service_label.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-size: 12px;
        """)
        
        self.tracker_service_combo = QComboBox()
        self.tracker_service_combo.addItem(get_text("tracker_service_instagram", self.current_language), "instagram")
        self.tracker_service_combo.addItem(get_text("tracker_service_tiktok", self.current_language), "tiktok")
        self.tracker_service_combo.setMinimumHeight(28)
        self.tracker_service_combo.setStyleSheet("""
            QComboBox {
                background-color: rgba(25, 30, 50, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.45);
                border-radius: 6px;
                padding: 4px 10px;
                font-weight: bold;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox QAbstractItemView {
                background-color: rgba(15, 20, 35, 240);
                selection-background-color: rgba(0, 255, 136, 0.2);
                selection-color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.4);
                padding: 4px;
            }
        """)
        self.tracker_service_combo.currentIndexChanged.connect(self.update_tracker_service_state)
        
        service_layout.addWidget(service_label)
        service_layout.addWidget(self.tracker_service_combo)
        layout.addWidget(service_frame)
        
        controls_frame = QFrame()
        controls_frame.setStyleSheet("""
            QFrame {
                border: 1px solid rgba(0, 255, 136, 0.2);
                border-radius: 12px;
                background-color: rgba(12, 18, 30, 220);
            }
        """)
        controls_layout = QHBoxLayout(controls_frame)
        controls_layout.setSpacing(10)
        controls_layout.setContentsMargins(12, 12, 12, 12)
        
        self.tracker_instance_label = QLabel(get_text("tracker_instance_label", self.current_language))
        self.tracker_instance_label.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-size: 11px;
        """)
        self.tracker_instance_input = QLineEdit()
        self.tracker_instance_input.setText("https://invidious.snopyta.org")
        self.tracker_instance_input.setMinimumHeight(28)
        common_input_style = """
            QLineEdit {
                background-color: rgba(25, 30, 50, 220);
                border: 1px solid rgba(106, 125, 232, 0.45);
                border-radius: 6px;
                color: #ffffff;
                padding: 6px 10px;
                font-family: 'Segoe UI';
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #00ff88;
            }
        """
        self.tracker_instance_input.setStyleSheet(common_input_style)
        
        self.tracker_channel_input = QLineEdit()
        self.tracker_channel_input.setPlaceholderText(get_text("tracker_input_placeholder", self.current_language))
        self.tracker_channel_input.setMinimumHeight(28)
        self.tracker_channel_input.setStyleSheet(common_input_style)
        
        self.tracker_fetch_btn = DarkLinkButton(get_text("tracker_fetch_btn", self.current_language))
        self.tracker_fetch_btn.setMinimumSize(110, 32)
        self.tracker_fetch_btn.clicked.connect(self.fetch_channel_info)
        self.buttons_list.append(self.tracker_fetch_btn)
        
        controls_layout.addWidget(self.tracker_instance_label)
        controls_layout.addWidget(self.tracker_instance_input, 2)
        controls_layout.addWidget(self.tracker_channel_input, 2)
        controls_layout.addWidget(self.tracker_fetch_btn)
        
        layout.addWidget(controls_frame)
        
        self.tracker_status_label = QLabel("")
        self.tracker_status_label.setStyleSheet("color: #FFD700; font-weight: bold; font-size: 10px; padding: 4px;")
        layout.addWidget(self.tracker_status_label)
        
        self.tracker_output = QTextEdit()
        self.tracker_output.setReadOnly(True)
        self.tracker_output.setStyleSheet("""
            QTextEdit {
                background-color: rgba(20, 25, 35, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.3);
                border-radius: 6px;
                font-family: Consolas, Monaco;
                font-size: 11px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.tracker_output)

        # Añadir mini_banner.gif al final de la pestaña tracker
        banner_label = QLabel()
        pixmap = QPixmap("src/mini_banner.gif")  # Ruta relativa al directorio de ejecución
        banner_label.setPixmap(pixmap)
        banner_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(banner_label)

        self.tracker_service_requirements = {}
        self.update_tracker_service_state()
        
        widget.setLayout(layout)
        return widget
    
    def update_tracker_service_state(self):
        if not hasattr(self, "tracker_service_combo"):
            return
        service_key = self.tracker_service_combo.currentData()
        placeholder_map = {
            "instagram": get_text("tracker_instagram_placeholder", self.current_language),
            "tiktok": get_text("tracker_tiktok_placeholder", self.current_language),
        }
        placeholder = placeholder_map.get(service_key, get_text("tracker_service_placeholder", self.current_language))
        self.tracker_channel_input.setPlaceholderText(placeholder)
        
        self.tracker_instance_label.setVisible(False)
        self.tracker_instance_input.setVisible(False)
        self.tracker_instance_input.setEnabled(False)
        
        enabled_services = {"instagram", "tiktok"}
        if service_key in enabled_services:
            self.tracker_channel_input.setEnabled(True)
            self.tracker_fetch_btn.setEnabled(True)
            if service_key != "youtube":
                self.tracker_status_label.setText("")
        else:
            self.tracker_channel_input.setEnabled(False)
            self.tracker_fetch_btn.setEnabled(False)
            message = get_text("tracker_service_unavailable", self.current_language)
            requirements = self.tracker_service_requirements.get(service_key)
            if requirements:
                message += " " + get_text("tracker_service_requirements", self.current_language).format(requirements=requirements)
            self.tracker_status_label.setText(message)
    
    def fetch_channel_info(self):
        service_key = getattr(self.tracker_service_combo, "currentData", lambda: "youtube")()
        
        if service_key == "instagram":
            username = self.tracker_channel_input.text().strip().lstrip("@")
            if not username:
                QMessageBox.warning(self, "⚠️", get_text("tracker_username_required", self.current_language))
                return
            
            self.tracker_fetch_btn.setEnabled(False)
            self.tracker_status_label.setText(get_text("tracker_instagram_loading", self.current_language))
            self.tracker_output.clear()
            
            try:
                if self.instagram_thread and self.instagram_thread.isRunning():
                    self.instagram_thread.requestInterruption()
                    self.instagram_thread.wait(200)
            except:
                pass
            
            try:
                self.instagram_thread = InstagramScraperThread(username)
                self.instagram_thread.result_ready.connect(self.on_instagram_result)
                self.instagram_thread.error_occurred.connect(self.on_instagram_error)
                self.instagram_thread.start()
            except Exception as e:
                self.tracker_fetch_btn.setEnabled(True)
                self.tracker_status_label.setText(f"{get_text('tracker_error', self.current_language)}: {e}")
                self.instagram_thread = None
        
        elif service_key == "tiktok":
            username = self.tracker_channel_input.text().strip().lstrip("@")
            if not username:
                QMessageBox.warning(self, "⚠️", get_text("tracker_username_required", self.current_language))
                return
            self.tracker_fetch_btn.setEnabled(False)
            self.tracker_status_label.setText(get_text("tracker_tiktok_loading", self.current_language))
            self.tracker_output.clear()
            
            try:
                if self.tiktok_thread and self.tiktok_thread.isRunning():
                    self.tiktok_thread.requestInterruption()
                    self.tiktok_thread.wait(200)
            except:
                pass
            
            try:
                self.tiktok_thread = TikTokScraperThread(username)
                self.tiktok_thread.result_ready.connect(self.on_tiktok_result)
                self.tiktok_thread.error_occurred.connect(self.on_tiktok_error)
                self.tiktok_thread.start()
            except Exception as e:
                self.tracker_fetch_btn.setEnabled(True)
                self.tracker_status_label.setText(f"{get_text('tracker_error', self.current_language)}: {e}")
                self.tiktok_thread = None
        
        elif service_key == "threads":
            username = self.tracker_channel_input.text().strip().lstrip("@")
            if not username:
                QMessageBox.warning(self, "⚠️", get_text("tracker_username_required", self.current_language))
                return
            self.tracker_fetch_btn.setEnabled(False)
            self.tracker_status_label.setText(get_text("tracker_threads_loading", self.current_language))
            self.tracker_output.clear()
            
            try:
                if self.threads_thread and self.threads_thread.isRunning():
                    self.threads_thread.requestInterruption()
                    self.threads_thread.wait(200)
            except:
                pass
            
            try:
                self.threads_thread = ThreadsScraperThread(username)
                self.threads_thread.result_ready.connect(self.on_threads_result)
                self.threads_thread.error_occurred.connect(self.on_threads_error)
                self.threads_thread.start()
            except Exception as e:
                self.tracker_fetch_btn.setEnabled(True)
                self.tracker_status_label.setText(f"{get_text('tracker_error', self.current_language)}: {e}")
                self.threads_thread = None
        
        else:
            QMessageBox.information(self, "ℹ️", get_text("tracker_service_unavailable", self.current_language))
            self.update_tracker_service_state()
    
    def on_channel_result(self, data: dict):
        self.tracker_fetch_btn.setEnabled(True)
        self.tracker_status_label.setText("")
        self.invidious_thread = None
        
        def fmt_int(v):
            try:
                return f"{int(v):,}".replace(",", ".")
            except:
                return str(v) if v is not None else "?"
        
        author = data.get("author") or data.get("title") or "?"
        author_id = data.get("authorId") or data.get("id") or "?"
        subscribers = data.get("subscriberCount")
        total_views = data.get("totalViews") or data.get("viewCount")
        latest = data.get("latestVideos") or []
        
        base_url = self.tracker_instance_input.text().strip().rstrip('/')
        channel_url = f"{base_url}/channel/{author_id}"
        
        lines = []
        lines.append(f"{get_text('tracker_channel', self.current_language)}: {author}")
        lines.append(f"{get_text('tracker_id', self.current_language)}: {author_id}")
        lines.append(f"{get_text('tracker_subscribers', self.current_language)}: {fmt_int(subscribers)}")
        if total_views is not None:
            lines.append(f"{get_text('tracker_total_views', self.current_language)}: {fmt_int(total_views)}")
        lines.append(f"{get_text('tracker_channel_url', self.current_language)}: {channel_url}")
        lines.append("")
        lines.append(f"{get_text('tracker_latest_videos', self.current_language)}:")
        
        if latest:
            for v in latest[:10]:
                title = v.get("title") or "?"
                video_id = v.get("videoId") or ""
                views = v.get("viewCount")
                published = v.get("publishedText") or ""
                lines.append(f"- {title}  |  {fmt_int(views)} views  |  {published}  |  id={video_id}")
        else:
            lines.append(f"- {get_text('tracker_no_videos', self.current_language)}")
        
        self.tracker_output.setText("\n".join(lines))
    
    def on_channel_error(self, error_message: str):
        self.tracker_fetch_btn.setEnabled(True)
        self.tracker_status_label.setText(f"{get_text('tracker_error', self.current_language)}: {error_message}")
        self.invidious_thread = None
    
    def on_instagram_result(self, data: dict):
        self.tracker_fetch_btn.setEnabled(True)
        self.tracker_status_label.setText("")
        self.instagram_thread = None
        
        def fmt_int(value):
            try:
                return f"{int(value):,}".replace(",", ".")
            except:
                return str(value) if value is not None else "0"
        
        username = data.get("username", "?")
        full_name = data.get("full_name") or ""
        followers = data.get("followers")
        following = data.get("following")
        posts = data.get("posts")
        biography = data.get("biography") or ""
        external_url = data.get("external_url") or ""
        profile_pic = data.get("profile_pic_url") or ""
        profile_url = f"https://www.instagram.com/{username}/"
        
        lines = []
        header = f"{get_text('tracker_channel', self.current_language)}: @{username}"
        if full_name:
            header += f" ({full_name})"
        lines.append(header)
        lines.append(f"{get_text('tracker_followers', self.current_language)}: {fmt_int(followers)}")
        lines.append(f"{get_text('tracker_following', self.current_language)}: {fmt_int(following)}")
        lines.append(f"{get_text('tracker_posts', self.current_language)}: {fmt_int(posts)}")
        lines.append(f"{get_text('tracker_channel_url', self.current_language)}: {profile_url}")
        if profile_pic:
            lines.append(f"{get_text('tracker_profile_pic', self.current_language)}: {profile_pic}")
        if external_url:
            lines.append(f"{get_text('tracker_external_url', self.current_language)}: {external_url}")
        if biography:
            lines.append("")
            lines.append(f"{get_text('tracker_bio', self.current_language)}:")
            lines.append(biography)
        
        self.tracker_output.setText("\n".join(lines))
    
    def on_instagram_error(self, error_code: str):
        self.tracker_fetch_btn.setEnabled(True)
        self.instagram_thread = None
        if error_code == "__missing_instaloader__":
            message = get_text("tracker_instagram_missing_dep", self.current_language)
        elif error_code == "__profile_not_found__":
            message = get_text("tracker_instagram_not_found", self.current_language)
        elif error_code == "__profile_private__":
            message = get_text("tracker_instagram_private", self.current_language)
        else:
            message = f"{get_text('tracker_error', self.current_language)}: {error_code}"
        self.tracker_status_label.setText(message)
    
    def on_twitter_result(self, data: dict):
        self.tracker_fetch_btn.setEnabled(True)
        self.twitter_thread = None
        self.tracker_status_label.setText("")
        
        def fmt_int(value):
            try:
                return f"{int(value):,}".replace(",", ".")
            except:
                return str(value) if value is not None else "0"
        
        username = data.get("username") or ""
        displayname = data.get("displayname") or ""
        if username:
            header = f"{get_text('tracker_channel', self.current_language)}: @{username}"
            if displayname and displayname.lower() != username.lower():
                header += f" ({displayname})"
        else:
            header = f"{get_text('tracker_channel', self.current_language)}: {displayname or '?'}"
        lines = [header]
        lines.append(f"{get_text('tracker_followers', self.current_language)}: {fmt_int(data.get('followersCount'))}")
        lines.append(f"{get_text('tracker_following', self.current_language)}: {fmt_int(data.get('friendsCount'))}")
        lines.append(f"{get_text('tracker_posts', self.current_language)}: {fmt_int(data.get('statusesCount'))}")
        favorites = data.get("favoritesCount")
        if favorites is not None:
            lines.append(f"{get_text('tracker_likes', self.current_language)}: {fmt_int(favorites)}")
        created = data.get("created")
        if created:
            lines.append(f"{get_text('tracker_created', self.current_language)}: {created[:10]}")
        if data.get("verified"):
            lines.append(get_text("tracker_verified", self.current_language))
        if username:
            lines.append(f"{get_text('tracker_channel_url', self.current_language)}: https://twitter.com/{username}")
        if data.get("profileImageUrl"):
            lines.append(f"{get_text('tracker_profile_pic', self.current_language)}: {data.get('profileImageUrl')}")
        if data.get("description"):
            lines.append("")
            lines.append(f"{get_text('tracker_bio', self.current_language)}:")
            lines.append(data.get("description"))
        tweets = data.get("tweets") or []
        if tweets:
            lines.append("")
            lines.append(f"{get_text('tracker_latest_posts', self.current_language)}:")
            for tweet in tweets:
                content = tweet.get("content", "").replace("\n", " ")
                lines.append(f"- {content[:120]}... ({tweet.get('url', '')})")
        self.tracker_output.setText("\n".join(lines))
    
    def on_twitter_error(self, error_code: str):
        self.tracker_fetch_btn.setEnabled(True)
        self.twitter_thread = None
        if error_code == "__profile_not_found__":
            message = get_text("tracker_twitter_not_found", self.current_language)
        else:
            message = f"{get_text('tracker_error', self.current_language)}: {error_code}"
        self.tracker_status_label.setText(message)
    
    def on_tiktok_result(self, data: dict):
        self.tracker_fetch_btn.setEnabled(True)
        self.tiktok_thread = None
        self.tracker_status_label.setText("")
        
        def fmt_int(value):
            try:
                return f"{int(value):,}".replace(",", ".")
            except:
                return str(value) if value is not None else "0"
        
        username = data.get("uniqueId")
        display_name = data.get("nickname")
        channel_label = display_name or username or "?"
        if username:
            channel_line = f"{get_text('tracker_channel', self.current_language)}: @{username}"
            if display_name and display_name.lower() != username.lower():
                channel_line += f" ({display_name})"
        else:
            channel_line = f"{get_text('tracker_channel', self.current_language)}: {channel_label}"
        lines = [
            channel_line,
            f"{get_text('tracker_followers', self.current_language)}: {fmt_int(data.get('followers'))}",
            f"{get_text('tracker_following', self.current_language)}: {fmt_int(data.get('following'))}",
            f"{get_text('tracker_videos', self.current_language)}: {fmt_int(data.get('videos'))}",
            f"{get_text('tracker_likes', self.current_language)}: {fmt_int(data.get('likes'))}",
        ]
        if username:
            lines.append(f"{get_text('tracker_channel_url', self.current_language)}: https://www.tiktok.com/@{username}")
        if data.get("avatarLarger"):
            lines.append(f"{get_text('tracker_profile_pic', self.current_language)}: {data.get('avatarLarger')}")
        if data.get("bioLink"):
            lines.append(f"{get_text('tracker_external_url', self.current_language)}: {data.get('bioLink')}")
        if data.get("signature"):
            lines.append("")
            lines.append(f"{get_text('tracker_bio', self.current_language)}:")
            lines.append(data.get("signature"))
        if data.get("shareDesc"):
            lines.append("")
            lines.append(data.get("shareDesc"))
        self.tracker_output.setText("\n".join(lines))
    
    def on_tiktok_error(self, error_code: str):
        self.tracker_fetch_btn.setEnabled(True)
        self.tiktok_thread = None
        if error_code == "__profile_not_found__":
            message = get_text("tracker_tiktok_not_found", self.current_language)
        else:
            message = f"{get_text('tracker_error', self.current_language)}: {error_code}"
        self.tracker_status_label.setText(message)
    
    def on_threads_result(self, data: dict):
        self.tracker_fetch_btn.setEnabled(True)
        self.threads_thread = None
        self.tracker_status_label.setText("")
        
        lines = []
        title = data.get("title") or ""
        username = title.split("•")[0].strip() if "•" in title else title
        lines.append(f"{get_text('tracker_channel', self.current_language)}: {username}")
        lines.append(f"{get_text('tracker_channel_url', self.current_language)}: {data.get('canonical') or data.get('url')}")
        if data.get("image"):
            lines.append(f"{get_text('tracker_profile_pic', self.current_language)}: {data.get('image')}")
        if data.get("description"):
            lines.append("")
            lines.append(f"{get_text('tracker_bio', self.current_language)}:")
            lines.append(data.get("description"))
        self.tracker_output.setText("\n".join(lines))
    
    def on_threads_error(self, error_code: str):
        self.tracker_fetch_btn.setEnabled(True)
        self.threads_thread = None
        if error_code == "__profile_not_found__":
            message = get_text("tracker_threads_not_found", self.current_language)
        else:
            message = f"{get_text('tracker_error', self.current_language)}: {error_code}"
        self.tracker_status_label.setText(message)
    
    def create_license_widget(self):
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)
        
        self.status_label = QLabel("👤 Inicia sesión")
        self.status_label.setStyleSheet("""
            color: #FFD700;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 11px;
        """)
        
        self.username_label = QLabel("")
        self.username_label.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 10px;
        """)
        
        self.auth_btn = QPushButton("🔐 Activar")
        self.auth_btn.clicked.connect(self.show_auth_dialog)
        self.auth_btn.setMinimumSize(150, 24)
        self.auth_btn.setMaximumSize(150, 24)
        # Estilo neutro (no galáctico) para el botón de licencia
        self.auth_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(30, 40, 60, 200);
                color: #eaf2ff;
                border: 1px solid rgba(106, 125, 232, 0.5);
                border-radius: 6px;
                padding: 6px 10px;
                font-weight: 600;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: rgba(45, 60, 90, 220);
                border: 1px solid rgba(125, 150, 255, 0.8);
            }
            QPushButton:pressed {
                background-color: rgba(35, 50, 75, 220);
            }
        """)
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.username_label)
        layout.addWidget(self.auth_btn)
        
        self.license_widget_container = widget
        widget.setLayout(layout)
        widget.setStyleSheet("""
            background-color: rgba(26, 31, 46, 200);
            border: 1px solid rgba(106, 125, 232, 0.3);
            border-radius: 6px;
        """)
        widget.setMaximumHeight(50)
        
        return widget
    
    def on_license_status_changed(self, is_valid, username, status, expires=""):
        # Solo refrescar si el estado realmente cambia
        if self.is_pro != is_valid:
            self.is_pro = is_valid
            self.recreate_all_tabs() # Volver a crear todas las pestañas con el nuevo estado PRO
            
            if is_valid:
                self.status_label.setText("😎 Eres PRO")
                self.status_label.setStyleSheet("""
                    color: #00ff88;
                    font-weight: bold;
                    font-family: Segoe UI;
                    font-size: 12px;
                """)
                expiry_text = f"@{username}"
                if expires:
                    expiry_text += f" | Expira: {expires}"
                self.username_label.setText(expiry_text)
                self.username_label.setStyleSheet("""
                    color: #00ff88;
                    font-weight: bold;
                    font-family: Segoe UI;
                    font-size: 10px;
                """)
                self.auth_btn.setVisible(False)
                self.license_widget_container.setStyleSheet("""
                    background-color: rgba(20, 40, 30, 200);
                    border: 2px solid rgba(0, 255, 136, 0.5);
                    border-radius: 6px;
                """)
                if hasattr(self, 'tabs_widget') and hasattr(self, 'tools_tab_index'):
                    current_index = self.tabs_widget.currentIndex()
                    # Guardar los índices actuales antes de modificar
                    old_discord_index = getattr(self, 'discord_tab_index', None)
                    old_searcher_index = getattr(self, 'searcher_tab_index', None)
                    
                    self.tabs_widget.removeTab(self.tools_tab_index)
                    new_index = self.tabs_widget.addTab(self.create_tools_tab(), get_text("tools_tab", self.current_language))
                    self.tools_tab_index = new_index
                    
                    # Recrear pestaña de Discord con estado PRO (en su posición original)
                    if hasattr(self, 'discord_tab_index') and old_discord_index is not None:
                        # Encontrar la posición correcta (después de optimizer, antes de searcher)
                        optimizer_index = getattr(self, 'optimizer_tab_index', None)
                        if optimizer_index is not None and optimizer_index < self.tabs_widget.count():
                            insert_pos = optimizer_index + 1
                            self.tabs_widget.removeTab(self.discord_tab_index)
                            self.discord_tab_index = self.tabs_widget.insertTab(insert_pos, create_discord_tab(self.current_language, self.is_pro), get_text("discord_tab", self.current_language))
                            self.tabs_widget.setTabIcon(self.discord_tab_index, QIcon(get_asset_path("discord.ico")))
                            # Actualizar el índice de searcher si está después de discord
                            if hasattr(self, 'searcher_tab_index') and self.searcher_tab_index > old_discord_index:
                                self.searcher_tab_index = self.discord_tab_index + 1
                    
                    # Actualizar todos los índices después de las modificaciones
                    self.update_tab_indices()
                    
                    # Restaurar todos los iconos después de las modificaciones
                    self.tabs_widget.setIconSize(QSize(24, 24))
                    self.tabs_widget.setTabIcon(self.youtube_tab_index, QIcon(get_asset_path("youtube.ico")))
                    self.tabs_widget.setTabIcon(self.discord_tab_index, QIcon(get_asset_path("discord.ico")))
                    self.tabs_widget.setTabIcon(self.chrome_tab_index, QIcon(get_asset_path("chrome.gif")))
                    
                    if current_index == self.tools_tab_index or current_index == self.tabs_widget.count()-1:
                        self.tabs_widget.setCurrentIndex(self.tools_tab_index)
            else:
                self.status_label.setText("👤 Inicia sesión")
                self.status_label.setStyleSheet("""
                    color: #FFD700;
                    font-weight: bold;
                    font-family: Segoe UI;
                    font-size: 11px;
                """)
                self.username_label.setText("")
                self.auth_btn.setVisible(True)
                self.license_widget_container.setStyleSheet("""
                    background-color: rgba(26, 31, 46, 200);
                    border: 1px solid rgba(106, 125, 232, 0.3);
                    border-radius: 6px;
                """)
            # Si es PRO, o si ya no lo es, actualizamos el estado de las pestañas
            self.set_tabs_enabled(is_valid)

        # Siempre actualizamos el estado visual del widget de licencia
        if hasattr(self, 'license_widget_container'):
            self.license_widget_container.setMaximumHeight(50)
    
    def update_tab_indices(self):
        """Actualiza los índices de las pestañas buscándolos por su texto"""
        if not hasattr(self, 'tabs_widget'):
            return
        
        try:
            # Buscar cada pestaña por su texto traducido
            for i in range(self.tabs_widget.count()):
                tab_text = self.tabs_widget.tabText(i)
                
                if tab_text == get_text("ai_tab", self.current_language):
                    self.ai_tab_index = i
                elif tab_text == get_text("games_tab", self.current_language):
                    self.games_tab_index = i
                elif tab_text == get_text("system_tab", self.current_language):
                    self.optimizer_tab_index = i
                elif tab_text == get_text("discord_tab", self.current_language):
                    self.discord_tab_index = i
                elif tab_text == get_text("search_tab", self.current_language):
                    self.searcher_tab_index = i
                elif tab_text == get_text("chrome_tab", self.current_language):
                    self.chrome_tab_index = i
                elif tab_text == get_text("youtube_tab", self.current_language):
                    self.youtube_tab_index = i
                elif tab_text == get_text("music_tab", self.current_language):
                    self.music_tab_index = i
                elif tab_text == get_text("tools_tab", self.current_language):
                    self.tools_tab_index = i
                elif tab_text == get_text("contact_tab", self.current_language):
                    self.contact_tab_index = i
        except Exception as e:
            print(f"Error actualizando índices de pestañas: {e}")
    
    def set_buttons_enabled(self, enabled):
        for button in self.buttons_list:
            button.setEnabled(enabled)
    
    def set_tabs_enabled(self, enabled):
        """Habilita o deshabilita las pestañas según el estado PRO"""
        try:
            # Verificar que los índices existan y sean válidos antes de habilitar
            if not hasattr(self, 'tabs_widget'):
                return
                
            # Verificar cada índice antes de usarlo
            if hasattr(self, 'ai_tab_index') and 0 <= self.ai_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.ai_tab_index, enabled)
            if hasattr(self, 'games_tab_index') and 0 <= self.games_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.games_tab_index, enabled)
            if hasattr(self, 'optimizer_tab_index') and 0 <= self.optimizer_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.optimizer_tab_index, enabled)
            if hasattr(self, 'discord_tab_index') and 0 <= self.discord_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.discord_tab_index, enabled)
            if hasattr(self, 'searcher_tab_index') and 0 <= self.searcher_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.searcher_tab_index, enabled)
            if hasattr(self, 'chrome_tab_index') and 0 <= self.chrome_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.chrome_tab_index, enabled)
            if hasattr(self, 'youtube_tab_index') and 0 <= self.youtube_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.youtube_tab_index, enabled)
            if hasattr(self, 'music_tab_index') and 0 <= self.music_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.music_tab_index, enabled)
            if hasattr(self, 'tools_tab_index') and 0 <= self.tools_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.tools_tab_index, enabled)
            if hasattr(self, 'contact_tab_index') and 0 <= self.contact_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.contact_tab_index, True)
            if hasattr(self, 'tracker_tab_index') and 0 <= self.tracker_tab_index < self.tabs_widget.count():
                self.tabs_widget.setTabEnabled(self.tracker_tab_index, enabled)
        except Exception as e:
            print(f"Error al habilitar/deshabilitar pestañas: {e}")
            import traceback
            traceback.print_exc()
    
    def show_readme(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("📖 README")
        dialog.setGeometry(0, 0, 600, 500)
        dialog.setStyleSheet("""
            QDialog {
                background-color: rgba(15, 20, 25, 250);
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 8px;
            }
            QTextEdit {
                background-color: rgba(30, 30, 60, 200);
                border: 1px solid rgba(106, 125, 232, 0.3);
                border-radius: 4px;
                color: #00ff88;
                padding: 10px;
                font-family: Consolas, Monaco;
                font-size: 11px;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        readme_text = QTextEdit()
        readme_text.setReadOnly(True)
        
        readme_content = self._get_readme_content()
        readme_text.setText(readme_content)
        layout.addWidget(readme_text)
        
        close_btn = DarkLinkButton(get_text("close", self.current_language))
        close_btn.clicked.connect(dialog.close)
        close_btn.setMinimumSize(100, 32)
        layout.addWidget(close_btn)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def _get_readme_content(self):
        lang = self.current_language
        
        content_templates = {
            "es": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Manual del Cliente
═══════════════════════════════════════════════════════════════════

📋 CONTENIDO:
1. Características principales
2. Idiomas soportados
3. Información de licencia
4. Funcionalidades por pestaña
5. Soporte y contacto

═══════════════════════════════════════════════════════════════════
1️⃣ CARACTERÍSTICAS PRINCIPALES:
═══════════════════════════════════════════════════════════════════
✓ Interfaz moderna y elegante
✓ Múltiples idiomas disponibles
✓ Herramientas de optimización del sistema
✓ Gestor de juegos y aplicaciones
✓ Descargador de videos y música
✓ Herramientas avanzadas (PRO)
✓ Búsqueda avanzada con Chrome
✓ Chatbot con inteligencia artificial
✓ Integración con Discord
✓ Validación de licencia online/offline

═══════════════════════════════════════════════════════════════════
2️⃣ IDIOMAS SOPORTADOS:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Selecciona tu idioma en la esquina superior derecha.

═══════════════════════════════════════════════════════════════════
3️⃣ INFORMACIÓN DE LICENCIA:
═══════════════════════════════════════════════════════════════════
📌 LICENCIA OFFLINE:
Para usar la app sin conexión a internet, coloca un archivo
llamado "licence.txt" en la misma carpeta que el ejecutable (.exe).

El archivo debe contener tu clave de licencia.

📌 LICENCIA ONLINE:
Si no tienes licence.txt, la app intentará validar tu licencia
contra nuestros servidores (requiere conexión a internet).

📌 MODO PRUEBA:
Algunas funciones están limitadas sin licencia válida.
Las herramientas PRO se desbloquean con licencia activa.

═══════════════════════════════════════════════════════════════════
4️⃣ FUNCIONALIDADES POR PESTAÑA:
═══════════════════════════════════════════════════════════════════

🤖 PESTAÑA IA:
  • Chat interactivo con inteligencia artificial
  • Responde preguntas en tiempo real
  • Disponible en todos los idiomas

🎮 PESTAÑA JUEGOS:
  • Buscar y lanzar juegos instalados
  • Agregar juegos personalizados
  • Eliminar juegos de la lista
  • Búsqueda por nombre

⚙️ PESTAÑA SISTEMA:
  • Información del sistema en tiempo real
  • Optimización avanzada de PC
  • Opciones de gaming mode
  • Estadísticas del procesador y RAM
  • Modo agresivo para máximo rendimiento

🔍 PESTAÑA BÚSQUEDA:
  • Búsqueda rápida de archivos
  • Búsqueda avanzada
  • Búsqueda automática
  • Búsqueda relacionada

🌐 PESTAÑA CHROME:
  • Búsqueda profunda desde Chrome
  • Búsqueda de tendencias
  • Búsqueda de resultados relacionados
  • Requiere Google Chrome instalado

📹 PESTAÑA YOUTUBE:
  • Descargar videos de YouTube
  • Descargar en diferentes calidades
  • Guardar en carpeta personalizada

🎵 PESTAÑA MÚSICA:
  • Descargar música de YouTube
  • Búsqueda automática de canciones
  • Reproducción integrada
  • Conversión de formatos

💬 PESTAÑA DISCORD:
  • Generador de embeds personalizados
  • Vista previa de mensajes
  • Soporte completo de Discord

🛠️ PESTAÑA HERRAMIENTAS (PRO):
  Disponible solo con licencia válida:
  • Generador de contraseñas seguras
  • Renombrador masivo de archivos
  • Descargador por URL
  • Generador de carpetas
  • Ejecutor de scripts (.bat, .py)
  • Conversor de unidades
  • Conversor de archivos
  • Limpiador de temporales
  • Buscador de archivos duplicados

💬 PESTAÑA CONTACTO:
  • Envía mensajes directamente
  • Soporte al cliente
  • Reporta problemas

═══════════════════════════════════════════════════════════════════
5️⃣ ATAJOS DE TECLADO:
═══════════════════════════════════════════════════════════════════
[FIN] - Ocultar/mostrar menú principal

═══════════════════════════════════════════════════════════════════
❓ SOPORTE Y CONTACTO:
═══════════════════════════════════════════════════════════════════
Para reportar problemas, sugerencias o contactar con soporte:
• Usa la pestaña "Contacto"
• Incluye detalles del problema
• Nuestra respuesta es rápida

═══════════════════════════════════════════════════════════════════
Versión: 2.0
Última actualización: 2025
═══════════════════════════════════════════════════════════════════
""",
            "en": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Client Manual
═══════════════════════════════════════════════════════════════════

📋 CONTENTS:
1. Main Features
2. Supported Languages
3. License Information
4. Features by Tab
5. Support and Contact

═══════════════════════════════════════════════════════════════════
1️⃣ MAIN FEATURES:
═══════════════════════════════════════════════════════════════════
✓ Modern and elegant interface
✓ Multiple languages available
✓ System optimization tools
✓ Games and applications manager
✓ Videos and music downloader
✓ Advanced tools (PRO)
✓ Advanced search with Chrome
✓ AI chatbot
✓ Discord integration
✓ Online/offline license validation

═══════════════════════════════════════════════════════════════════
2️⃣ SUPPORTED LANGUAGES:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Select your language in the top right corner.

═══════════════════════════════════════════════════════════════════
3️⃣ LICENSE INFORMATION:
═══════════════════════════════════════════════════════════════════
📌 OFFLINE LICENSE:
To use the app without internet connection, place a file
named "licence.txt" in the same folder as the executable (.exe).

The file must contain your license key.

📌 ONLINE LICENSE:
If you don't have licence.txt, the app will try to validate
your license against our servers (requires internet).

📌 TRIAL MODE:
Some features are limited without a valid license.
PRO tools are unlocked with active license.

═══════════════════════════════════════════════════════════════════
4️⃣ FEATURES BY TAB:
═══════════════════════════════════════════════════════════════════

🤖 AI TAB:
  • Interactive chat with artificial intelligence
  • Answers questions in real-time
  • Available in all languages

🎮 GAMES TAB:
  • Search and launch installed games
  • Add custom games
  • Remove games from list
  • Search by name

⚙️ SYSTEM TAB:
  • Real-time system information
  • Advanced PC optimization
  • Gaming mode options
  • Processor and RAM statistics
  • Aggressive mode for maximum performance

🔍 SEARCH TAB:
  • Quick file search
  • Advanced search
  • Automatic search
  • Related search

🌐 CHROME TAB:
  • Deep search from Chrome
  • Trending search
  • Related results search
  • Requires Google Chrome installed

📹 YOUTUBE TAB:
  • Download YouTube videos
  • Download in different qualities
  • Save to custom folder

🎵 MUSIC TAB:
  • Download music from YouTube
  • Automatic song search
  • Integrated playback
  • Format conversion

💬 DISCORD TAB:
  • Custom embed generator
  • Message preview
  • Full Discord support

🛠️ TOOLS TAB (PRO):
  Available only with valid license:
  • Secure password generator
  • Bulk file renamer
  • URL downloader
  • Folder generator
  • Script executor (.bat, .py)
  • Unit converter
  • File converter
  • Temporary cleaner
  • Duplicate file finder

💬 CONTACT TAB:
  • Send messages directly
  • Customer support
  • Report issues

═══════════════════════════════════════════════════════════════════
5️⃣ KEYBOARD SHORTCUTS:
═══════════════════════════════════════════════════════════════════
[END] - Hide/show main menu

═══════════════════════════════════════════════════════════════════
❓ SUPPORT AND CONTACT:
═══════════════════════════════════════════════════════════════════
To report issues, suggestions, or contact support:
• Use the "Contact" tab
• Include problem details
• We respond quickly

═══════════════════════════════════════════════════════════════════
Version: 2.0
Last updated: 2025
═══════════════════════════════════════════════════════════════════
""",
            "fr": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Manuel Client
═══════════════════════════════════════════════════════════════════

📋 CONTENU:
1. Caractéristiques principales
2. Langues supportées
3. Information sur la licence
4. Fonctionnalités par onglet
5. Support et contact

═══════════════════════════════════════════════════════════════════
1️⃣ CARACTÉRISTIQUES PRINCIPALES:
═══════════════════════════════════════════════════════════════════
✓ Interface moderne et élégante
✓ Plusieurs langues disponibles
✓ Outils d'optimisation système
✓ Gestionnaire de jeux et applications
✓ Téléchargeur vidéos et musique
✓ Outils avancés (PRO)
✓ Recherche avancée avec Chrome
✓ Chatbot IA
✓ Intégration Discord
✓ Validation de licence en ligne/hors ligne

═══════════════════════════════════════════════════════════════════
2️⃣ LANGUES SUPPORTÉES:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Sélectionnez votre langue en haut à droite.

═══════════════════════════════════════════════════════════════════
3️⃣ INFORMATION SUR LA LICENCE:
═══════════════════════════════════════════════════════════════════
📌 LICENCE HORS LIGNE:
Pour utiliser l'app sans connexion Internet, placez un fichier
nommé "licence.txt" dans le même dossier que l'exécutable (.exe).

Le fichier doit contenir votre clé de licence.

📌 LICENCE EN LIGNE:
Si vous n'avez pas licence.txt, l'app validera votre licence
contre nos serveurs (nécessite Internet).

📌 MODE ESSAI:
Certaines fonctionnalités sont limitées sans licence valide.
Les outils PRO se déverrouillent avec licence active.

═══════════════════════════════════════════════════════════════════
4️⃣ FONCTIONNALITÉS PAR ONGLET:
═══════════════════════════════════════════════════════════════════

🤖 ONGLET IA:
  • Chat interactif avec intelligence artificielle
  • Répond aux questions en temps réel
  • Disponible en toutes les langues

🎮 ONGLET JEUX:
  • Rechercher et lancer des jeux installés
  • Ajouter des jeux personnalisés
  • Supprimer des jeux de la liste
  • Recherche par nom

⚙️ ONGLET SYSTÈME:
  • Informations système en temps réel
  • Optimisation avancée du PC
  • Options mode gaming
  • Statistiques processeur et RAM
  • Mode agressif pour performance maximale

🔍 ONGLET RECHERCHE:
  • Recherche rapide de fichiers
  • Recherche avancée
  • Recherche automatique
  • Recherche associée

🌐 ONGLET CHROME:
  • Recherche approfondie depuis Chrome
  • Recherche de tendances
  • Recherche de résultats associés
  • Google Chrome installé requis

📹 ONGLET YOUTUBE:
  • Télécharger des vidéos YouTube
  • Télécharger en différentes qualités
  • Enregistrer dans dossier personnalisé

🎵 ONGLET MUSIQUE:
  • Télécharger musique depuis YouTube
  • Recherche automatique de chansons
  • Lecture intégrée
  • Conversion de formats

💬 ONGLET DISCORD:
  • Générateur d'embeds personnalisés
  • Aperçu des messages
  • Support Discord complet

🛠️ ONGLET OUTILS (PRO):
  Disponible uniquement avec licence valide:
  • Générateur de mots de passe sécurisés
  • Renommeur de fichiers en masse
  • Téléchargeur par URL
  • Générateur de dossiers
  • Exécuteur de scripts (.bat, .py)
  • Convertisseur d'unités
  • Convertisseur de fichiers
  • Nettoyeur temporaire
  • Chercheur de fichiers en double

💬 ONGLET CONTACT:
  • Envoyez des messages directement
  • Support client
  • Signaler des problèmes

═══════════════════════════════════════════════════════════════════
5️⃣ RACCOURCIS CLAVIER:
═══════════════════════════════════════════════════════════════════
[FIN] - Masquer/afficher le menu principal

═══════════════════════════════════════════════════════════════════
❓ SUPPORT ET CONTACT:
═══════════════════════════════════════════════════════════════════
Pour signaler des problèmes, des suggestions ou contacter le support:
• Utilisez l'onglet "Contact"
• Incluez les détails du problème
• Nous répondons rapidement

═══════════════════════════════════════════════════════════════════
Version: 2.0
Mise à jour: 2025
═══════════════════════════════════════════════════════════════════
""",
            "de": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Kundenhandbuch
═══════════════════════════════════════════════════════════════════

📋 INHALTE:
1. Hauptfunktionen
2. Unterstützte Sprachen
3. Lizenzinformationen
4. Funktionen nach Reiter
5. Support und Kontakt

═══════════════════════════════════════════════════════════════════
1️⃣ HAUPTFUNKTIONEN:
═══════════════════════════════════════════════════════════════════
✓ Moderne und elegante Benutzeroberfläche
✓ Mehrere Sprachen verfügbar
✓ Systemoptimierungswerkzeuge
✓ Spiele- und Anwendungsverwaltung
✓ Video- und Musik-Downloader
✓ Erweiterte Tools (PRO)
✓ Erweiterte Suche mit Chrome
✓ KI-Chatbot
✓ Discord-Integration
✓ Online-/Offline-Lizenzvalidierung

═══════════════════════════════════════════════════════════════════
2️⃣ UNTERSTÜTZTE SPRACHEN:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Wählen Sie Ihre Sprache in der oberen rechten Ecke.

═══════════════════════════════════════════════════════════════════
3️⃣ LIZENZINFORMATIONEN:
═══════════════════════════════════════════════════════════════════
📌 OFFLINE-LIZENZ:
Um die App ohne Internetverbindung zu verwenden, platzieren Sie eine
Datei namens "licence.txt" im selben Ordner wie die ausführbare
Datei (.exe).

Die Datei muss Ihren Lizenzschlüssel enthalten.

📌 ONLINE-LIZENZ:
Wenn Sie keine licence.txt haben, validiert die App Ihre Lizenz
gegen unsere Server (benötigt Internet).

📌 TESTMODUS:
Einige Funktionen sind ohne gültige Lizenz begrenzt.
PRO-Tools werden mit aktiver Lizenz freigeschaltet.

═══════════════════════════════════════════════════════════════════
4️⃣ FUNKTIONEN NACH REITER:
═══════════════════════════════════════════════════════════════════

🤖 KI-REITER:
  • Interaktiver Chat mit künstlicher Intelligenz
  • Beantwortet Fragen in Echtzeit
  • In allen Sprachen verfügbar

🎮 SPIELE-REITER:
  • Installierte Spiele suchen und starten
  • Benutzerdefinierte Spiele hinzufügen
  • Spiele aus der Liste entfernen
  • Suche nach Name

⚙️ SYSTEM-REITER:
  • Systeminformationen in Echtzeit
  • Erweiterte PC-Optimierung
  • Gaming-Modus-Optionen
  • Prozessor- und RAM-Statistiken
  • Aggressiver Modus für maximale Leistung

🔍 SUCH-REITER:
  • Schnelle Dateisuche
  • Erweiterte Suche
  • Automatische Suche
  • Zugehörige Suche

🌐 CHROME-REITER:
  • Tiefensuche von Chrome
  • Trend-Suche
  • Suche nach verwandten Ergebnissen
  • Google Chrome erforderlich

📹 YOUTUBE-REITER:
  • YouTube-Videos herunterladen
  • In verschiedenen Qualitäten herunterladen
  • In benutzerdefinierten Ordner speichern

🎵 MUSIK-REITER:
  • Musik von YouTube herunterladen
  • Automatische Liedsuche
  • Integrierte Wiedergabe
  • Formatkonvertierung

💬 DISCORD-REITER:
  • Benutzerdefinierter Embed-Generator
  • Nachrichtenvorschau
  • Vollständige Discord-Unterstützung

🛠️ TOOLS-REITER (PRO):
  Nur mit gültiger Lizenz verfügbar:
  • Sichere Passwortgenerator
  • Massen-Dateiumbenenner
  • URL-Downloader
  • Ordnergenerator
  • Script-Executor (.bat, .py)
  • Einheitenkonverter
  • Dateikonverter
  • Temp-Cleaner
  • Duplikat-Dateifinder

💬 KONTAKT-REITER:
  • Nachricht direkt senden
  • Kundenunterstützung
  • Probleme melden

═══════════════════════════════════════════════════════════════════
5️⃣ TASTENKOMBINATIONEN:
═══════════════════════════════════════════════════════════════════
[ENDE] - Hauptmenü ausblenden/anzeigen

═══════════════════════════════════════════════════════════════════
❓ SUPPORT UND KONTAKT:
═══════════════════════════════════════════════════════════════════
Um Probleme zu melden, Vorschläge zu machen oder den Support zu
kontaktieren:
• Verwenden Sie den Reiter "Kontakt"
• Geben Sie Problemdetails an
• Wir antworten schnell

═══════════════════════════════════════════════════════════════════
Version: 2.0
Letzte Aktualisierung: 2025
═══════════════════════════════════════════════════════════════════
""",
            "ru": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Руководство клиента
═══════════════════════════════════════════════════════════════════

📋 СОДЕРЖАНИЕ:
1. Основные возможности
2. Поддерживаемые языки
3. Информация о лицензии
4. Функции по вкладкам
5. Поддержка и контакты

═══════════════════════════════════════════════════════════════════
1️⃣ ОСНОВНЫЕ ВОЗМОЖНОСТИ:
═══════════════════════════════════════════════════════════════════
✓ Современный и элегантный интерфейс
✓ Доступны несколько языков
✓ Инструменты оптимизации системы
✓ Менеджер игр и приложений
✓ Загрузчик видео и музыки
✓ Продвинутые инструменты (PRO)
✓ Расширенный поиск с Chrome
✓ Чатбот ИИ
✓ Интеграция Discord
✓ Онлайн/оффлайн валидация лицензии

═══════════════════════════════════════════════════════════════════
2️⃣ ПОДДЕРЖИВАЕМЫЕ ЯЗЫКИ:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Выберите язык в правом верхнем углу.

═══════════════════════════════════════════════════════════════════
3️⃣ ИНФОРМАЦИЯ О ЛИЦЕНЗИИ:
═══════════════════════════════════════════════════════════════════
📌 ОФФЛАЙН ЛИЦЕНЗИЯ:
Для использования приложения без интернета разместите файл
"licence.txt" в той же папке, что и исполняемый файл (.exe).

Файл должен содержать ваш лицензионный ключ.

📌 ОНЛАЙН ЛИЦЕНЗИЯ:
Если у вас нет файла licence.txt, приложение проверит вашу
лицензию на наших серверах (требует интернет).

📌 РЕЖИМ ПРОБНОЙ ВЕРСИИ:
Некоторые функции ограничены без действительной лицензии.
Инструменты PRO разблокируются с активной лицензией.

═══════════════════════════════════════════════════════════════════
4️⃣ ФУНКЦИИ ПО ВКЛАДКАМ:
═══════════════════════════════════════════════════════════════════

🤖 ВКЛАДКА ИИ:
  • Интерактивный чат с искусственным интеллектом
  • Ответы на вопросы в реальном времени
  • Доступно на всех языках

🎮 ВКЛАДКА ИГРЫ:
  • Поиск и запуск установленных игр
  • Добавление пользовательских игр
  • Удаление игр из списка
  • Поиск по названию

⚙️ ВКЛАДКА СИСТЕМА:
  • Информация о системе в реальном времени
  • Расширенная оптимизация ПК
  • Опции режима игр
  • Статистика процессора и ОЗУ
  • Агрессивный режим для максимальной производительности

🔍 ВКЛАДКА ПОИСК:
  • Быстрый поиск файлов
  • Расширенный поиск
  • Автоматический поиск
  • Связанный поиск

🌐 ВКЛАДКА CHROME:
  • Глубокий поиск из Chrome
  • Поиск трендов
  • Поиск связанных результатов
  • Требуется установленный Google Chrome

📹 ВКЛАДКА YOUTUBE:
  • Загрузка видео с YouTube
  • Загрузка в разных качествах
  • Сохранение в пользовательской папке

🎵 ВКЛАДКА МУЗЫКА:
  • Загрузка музыки с YouTube
  • Автоматический поиск песен
  • Встроенный плеер
  • Конвертация формата

💬 ВКЛАДКА DISCORD:
  • Генератор пользовательских встроек
  • Предпросмотр сообщений
  • Полная поддержка Discord

🛠️ ВКЛАДКА ИНСТРУМЕНТЫ (PRO):
  Доступна только с действительной лицензией:
  • Генератор безопасных паролей
  • Массовое переименование файлов
  • Загрузчик по URL
  • Генератор папок
  • Выполнитель скриптов (.bat, .py)
  • Конвертер единиц
  • Конвертер файлов
  • Очиститель временных файлов
  • Поиск дублированных файлов

💬 ВКЛАДКА КОНТАКТЫ:
  • Отправка сообщений напрямую
  • Поддержка клиентов
  • Сообщение о проблемах

═══════════════════════════════════════════════════════════════════
5️⃣ КЛАВИАТУРНЫЕ СОКРАЩЕНИЯ:
═══════════════════════════════════════════════════════════════════
[END] - Скрыть/показать главное меню

═══════════════════════════════════════════════════════════════════
❓ ПОДДЕРЖКА И КОНТАКТЫ:
═══════════════════════════════════════════════════════════════════
Для сообщения о проблемах, предложений или контакта поддержки:
• Используйте вкладку "Контакты"
• Включите подробности проблемы
• Мы ответим быстро

═══════════════════════════════════════════════════════════════════
Версия: 2.0
Последнее обновление: 2025
═══════════════════════════════════════════════════════════════════
""",
            "pt": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - Manual do Cliente
═══════════════════════════════════════════════════════════════════

📋 CONTEÚDO:
1. Principais recursos
2. Idiomas suportados
3. Informações de licença
4. Recursos por aba
5. Suporte e contato

═══════════════════════════════════════════════════════════════════
1️⃣ PRINCIPAIS RECURSOS:
═══════════════════════════════════════════════════════════════════
✓ Interface moderna e elegante
✓ Múltiplos idiomas disponíveis
✓ Ferramentas de otimização de sistema
✓ Gerenciador de jogos e aplicativos
✓ Download de vídeos e música
✓ Ferramentas avançadas (PRO)
✓ Busca avançada com Chrome
✓ Chatbot de IA
✓ Integração com Discord
✓ Validação de licença online/offline

═══════════════════════════════════════════════════════════════════
2️⃣ IDIOMAS SUPORTADOS:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

Selecione seu idioma no canto superior direito.

═══════════════════════════════════════════════════════════════════
3️⃣ INFORMAÇÕES DE LICENÇA:
═══════════════════════════════════════════════════════════════════
📌 LICENÇA OFFLINE:
Para usar o aplicativo sem conexão com internet, coloque um arquivo
chamado "licence.txt" na mesma pasta do executável (.exe).

O arquivo deve conter sua chave de licença.

📌 LICENÇA ONLINE:
Se você não tiver licence.txt, o aplicativo validará sua licença
contra nossos servidores (requer internet).

📌 MODO DE TESTE:
Alguns recursos são limitados sem uma licença válida.
As ferramentas PRO são desbloqueadas com licença ativa.

═══════════════════════════════════════════════════════════════════
4️⃣ RECURSOS POR ABA:
═══════════════════════════════════════════════════════════════════

🤖 ABA IA:
  • Chat interativo com inteligência artificial
  • Responde perguntas em tempo real
  • Disponível em todos os idiomas

🎮 ABA JOGOS:
  • Pesquisar e lançar jogos instalados
  • Adicionar jogos personalizados
  • Remover jogos da lista
  • Pesquisa por nome

⚙️ ABA SISTEMA:
  • Informações de sistema em tempo real
  • Otimização avançada de PC
  • Opções de modo gaming
  • Estatísticas de processador e RAM
  • Modo agressivo para máximo desempenho

🔍 ABA PESQUISA:
  • Pesquisa rápida de arquivos
  • Pesquisa avançada
  • Pesquisa automática
  • Pesquisa relacionada

🌐 ABA CHROME:
  • Pesquisa profunda do Chrome
  • Pesquisa de tendências
  • Pesquisa de resultados relacionados
  • Google Chrome instalado necessário

📹 ABA YOUTUBE:
  • Baixar vídeos do YouTube
  • Baixar em diferentes qualidades
  • Salvar em pasta personalizada

🎵 ABA MÚSICA:
  • Baixar música do YouTube
  • Busca automática de músicas
  • Reprodutor integrado
  • Conversão de formatos

💬 ABA DISCORD:
  • Gerador de embeds personalizados
  • Visualização de mensagens
  • Suporte completo do Discord

🛠️ ABA FERRAMENTAS (PRO):
  Disponível apenas com licença válida:
  • Gerador de senhas seguras
  • Renomeador de arquivos em lote
  • Download por URL
  • Gerador de pastas
  • Executor de scripts (.bat, .py)
  • Conversor de unidades
  • Conversor de arquivos
  • Limpador de temporários
  • Localizador de arquivos duplicados

💬 ABA CONTATO:
  • Enviar mensagens diretamente
  • Suporte ao cliente
  • Relatar problemas

═══════════════════════════════════════════════════════════════════
5️⃣ ATALHOS DE TECLADO:
═══════════════════════════════════════════════════════════════════
[FIM] - Ocultar/mostrar menu principal

═══════════════════════════════════════════════════════════════════
❓ SUPORTE E CONTATO:
═══════════════════════════════════════════════════════════════════
Para relatar problemas, sugestões ou entrar em contato com suporte:
• Use a aba "Contato"
• Inclua detalhes do problema
• Respondemos rapidamente

═══════════════════════════════════════════════════════════════════
Versão: 2.0
Última atualização: 2025
═══════════════════════════════════════════════════════════════════
""",
            "ja": """
═══════════════════════════════════════════════════════════════════
🔗 DarKlinca Services v2 - クライアントマニュアル
═══════════════════════════════════════════════════════════════════

📋 コンテンツ:
1. 主要機能
2. サポートされている言語
3. ライセンス情報
4. タブ別機能
5. サポートと連絡先

═══════════════════════════════════════════════════════════════════
1️⃣ 主要機能:
═══════════════════════════════════════════════════════════════════
✓ モダンでエレガントなインターフェース
✓ 複数言語に対応
✓ システム最適化ツール
✓ ゲームとアプリケーションマネージャー
✓ ビデオと音楽ダウンローダー
✓ 高度なツール（PRO）
✓ Chromeを使用した高度な検索
✓ AIチャットボット
✓ Discord統合
✓ オンライン/オフラインライセンス検証

═══════════════════════════════════════════════════════════════════
2️⃣ サポートされている言語:
═══════════════════════════════════════════════════════════════════
🇪🇸 Español
🇬🇧 English
🇫🇷 Français
🇩🇪 Deutsch
🇷🇺 Русский
🇵🇹 Português
🇯🇵 日本語

右上隅で言語を選択してください。

═══════════════════════════════════════════════════════════════════
3️⃣ ライセンス情報:
═══════════════════════════════════════════════════════════════════
📌 オフラインライセンス:
インターネット接続なしでアプリを使用するには、
実行可能ファイル（.exe）と同じフォルダに
"licence.txt"ファイルを配置します。

ファイルはライセンスキーを含む必要があります。

📌 オンラインライセンス:
licence.txtがない場合、アプリはサーバーに対して
ライセンスを検証します（インターネット接続が必要）。

📌 トライアルモード:
有効なライセンスなしでは、いくつかの機能が制限されます。
PROツールはアクティブなライセンスで解除されます。

═══════════════════════════════════════════════════════════════════
4️⃣ タブ別機能:
═══════════════════════════════════════════════════════════════════

🤖 AIタブ:
  • AIとのインタラクティブチャット
  • リアルタイムで質問に回答
  • すべての言語で利用可能

🎮 ゲームタブ:
  • インストール済みゲームの検索と起動
  • カスタムゲームの追加
  • リストからゲームを削除
  • 名前で検索

⚙️ システムタブ:
  • リアルタイムシステム情報
  • 高度なPC最適化
  • ゲーミングモードオプション
  • プロセッサとRAM統計
  • 最大パフォーマンスのための攻撃的モード

🔍 検索タブ:
  • ファイルの高速検索
  • 詳細検索
  • 自動検索
  • 関連検索

🌐 Chromeタブ:
  • Chromeからの深い検索
  • トレンド検索
  • 関連結果の検索
  • Google Chromeのインストールが必要

📹 YouTubeタブ:
  • YouTubeビデオのダウンロード
  • 異なる品質でダウンロード
  • カスタムフォルダに保存

🎵 音楽タブ:
  • YouTubeから音楽をダウンロード
  • 自動曲検索
  • 統合再生
  • 形式変換

💬 Discordタブ:
  • カスタムエンベドジェネレータ
  • メッセージプレビュー
  • 完全なDiscordサポート

🛠️ ツールタブ（PRO）:
  有効なライセンスの場合のみ利用可能:
  • セキュアなパスワードジェネレータ
  • 一括ファイルリネーマー
  • URLダウンローダー
  • フォルダジェネレータ
  • スクリプト実行機能（.bat、.py）
  • ユニット変換ツール
  • ファイルコンバーター
  • 一時ファイルクリーナー
  • 重複ファイルファインダー

💬 連絡先タブ:
  • メッセージを直接送信
  • カスタマーサポート
  • 問題を報告

═══════════════════════════════════════════════════════════════════
5️⃣ キーボードショートカット:
═══════════════════════════════════════════════════════════════════
[END] - メインメニューを非表示/表示

═══════════════════════════════════════════════════════════════════
❓ サポートと連絡先:
═══════════════════════════════════════════════════════════════════
問題を報告、提案する、またはサポートに連絡するには:
• 「連絡先」タブを使用してください
• 問題の詳細を含めてください
• 迅速にお応えします

═══════════════════════════════════════════════════════════════════
バージョン: 2.0
最終更新: 2025
═══════════════════════════════════════════════════════════════════
"""
        }
        
        return content_templates.get(lang, content_templates.get("es", "❌ Contenido no disponible"))
    
    def validate_local_license(self):
        try:
            if hasattr(sys, 'frozen'):
                exe_dir = os.path.dirname(sys.executable)
            else:
                exe_dir = os.path.dirname(os.path.abspath(__file__))
            
            license_file = os.path.join(exe_dir, "licence.txt")
            
            if os.path.exists(license_file):
                with open(license_file, 'r', encoding='utf-8') as f:
                    license_key = f.read().strip()
                
                if license_key:
                    success, msg = self.keyauth_validator.license_validate(license_key)
                    if success:
                        self.is_pro = True
                        # Asegurarse de que los índices estén correctos antes de habilitar
                        if hasattr(self, 'tabs_widget'):
                            self.set_buttons_enabled(True)
                            self.set_tabs_enabled(True)
            else:
                print(f"Licencia no encontrada en: {license_file}")
        except Exception as e:
            print(f"Error validando licencia local: {e}")
    
    def show_auth_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("🔐 Activar Licencia")
        dialog.setGeometry(0, 0, 420, 400)
        dialog.setStyleSheet("""
            QDialog {
                background-color: rgba(15, 20, 25, 250);
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 8px;
            }
            QLineEdit {
                background-color: rgba(30, 30, 60, 200);
                border: 1px solid rgba(106, 125, 232, 0.3);
                border-radius: 4px;
                color: #00ff88;
                padding: 6px;
                font-family: Segoe UI;
            }
            QLineEdit:focus {
                border: 1px solid rgba(106, 125, 232, 0.6);
                background-color: rgba(30, 30, 80, 200);
            }
            QLabel {
                color: #ffffff;
                font-weight: bold;
                font-family: Segoe UI;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        title = QLabel(get_text("select_option", self.current_language))
        title.setStyleSheet("font-size: 12px; margin-bottom: 10px;")
        layout.addWidget(title)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        login_btn = DarkLinkButton(get_text("login", self.current_language))
        login_btn.setMinimumSize(130, 32)
        login_btn.clicked.connect(lambda: self.auth_login_dialog(dialog))
        
        register_btn = DarkLinkButton("Registrarse")
        register_btn.setMinimumSize(130, 32)
        register_btn.clicked.connect(lambda: self.auth_register_dialog(dialog))
        
        license_btn = DarkLinkButton("Solo Licencia")
        license_btn.setMinimumSize(130, 32)
        license_btn.clicked.connect(lambda: self.auth_license_dialog(dialog))
        
        btn_layout.addStretch()
        btn_layout.addWidget(login_btn)
        btn_layout.addWidget(register_btn)
        btn_layout.addWidget(license_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def auth_login_dialog(self, parent_dialog):
        dialog = QDialog(self)
        dialog.setWindowTitle(get_text("login_title", self.current_language))
        dialog.setGeometry(0, 0, 350, 250)
        dialog.setStyleSheet(parent_dialog.styleSheet())
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        user_label = QLabel("Usuario:")
        user_input = QLineEdit()
        user_input.setPlaceholderText("Tu usuario...")
        
        pass_label = QLabel(get_text("password_label", self.current_language))
        pass_input = QLineEdit()
        pass_input.setPlaceholderText(get_text("password_placeholder", self.current_language))
        pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        code_label = QLabel(get_text("code_2fa_label", self.current_language))
        code_input = QLineEdit()
        code_input.setPlaceholderText(get_text("code_2fa_placeholder", self.current_language))
        
        layout.addWidget(user_label)
        layout.addWidget(user_input)
        layout.addWidget(pass_label)
        layout.addWidget(pass_input)
        layout.addWidget(code_label)
        layout.addWidget(code_input)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        ok_btn = DarkLinkButton("Activar")
        ok_btn.setMinimumSize(110, 32)
        cancel_btn = DarkLinkButton(get_text("cancel", self.current_language))
        cancel_btn.setMinimumSize(110, 32)
        
        def do_login():
            username = user_input.text().strip()
            password = pass_input.text().strip()
            code = code_input.text().strip()
            
            if not username or not password:
                QMessageBox.warning(dialog, "❌", get_text("user_pass_required", self.current_language))
                return
            
            success, msg = self.keyauth_validator.login(username, password, code)
            if success:
                QMessageBox.information(dialog, "✓", msg)
                parent_dialog.close()
                dialog.close()
            else:
                QMessageBox.critical(dialog, "❌", get_text("error", self.current_language).format(msg=msg))
        
        ok_btn.clicked.connect(do_login)
        cancel_btn.clicked.connect(dialog.close)
        
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def auth_register_dialog(self, parent_dialog):
        dialog = QDialog(self)
        dialog.setWindowTitle("Registrarse")
        dialog.setGeometry(0, 0, 350, 300)
        dialog.setStyleSheet(parent_dialog.styleSheet())
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        user_label = QLabel("Usuario:")
        user_input = QLineEdit()
        user_input.setPlaceholderText("Tu nuevo usuario...")
        
        pass_label = QLabel(get_text("password_label", self.current_language))
        pass_input = QLineEdit()
        pass_input.setPlaceholderText(get_text("password_placeholder", self.current_language))
        pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        key_label = QLabel("Clave de Licencia:")
        key_input = QLineEdit()
        key_input.setPlaceholderText("Tu clave de licencia...")
        
        layout.addWidget(user_label)
        layout.addWidget(user_input)
        layout.addWidget(pass_label)
        layout.addWidget(pass_input)
        layout.addWidget(key_label)
        layout.addWidget(key_input)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        ok_btn = DarkLinkButton("Registrar")
        ok_btn.setMinimumSize(110, 32)
        cancel_btn = DarkLinkButton(get_text("cancel", self.current_language))
        cancel_btn.setMinimumSize(110, 32)
        
        def do_register():
            username = user_input.text().strip()
            password = pass_input.text().strip()
            license_key = key_input.text().strip()
            
            if not username or not password or not license_key:
                QMessageBox.warning(dialog, "❌", "Todos los campos son requeridos")
                return
            
            success, msg = self.keyauth_validator.register(username, password, license_key)
            if success:
                QMessageBox.information(dialog, "✓", msg)
                parent_dialog.close()
                dialog.close()
            else:
                QMessageBox.critical(dialog, "❌", get_text("error", self.current_language).format(msg=msg))
        
        ok_btn.clicked.connect(do_register)
        cancel_btn.clicked.connect(dialog.close)
        
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def auth_license_dialog(self, parent_dialog):
        dialog = QDialog(self)
        dialog.setWindowTitle("Activar Licencia")
        dialog.setGeometry(0, 0, 350, 250)
        dialog.setStyleSheet(parent_dialog.styleSheet())
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        key_label = QLabel("Clave de Licencia:")
        key_input = QLineEdit()
        key_input.setPlaceholderText("Tu clave de licencia...")
        
        code_label = QLabel(get_text("code_2fa_label", self.current_language))
        code_input = QLineEdit()
        code_input.setPlaceholderText(get_text("code_2fa_placeholder", self.current_language))
        
        layout.addWidget(key_label)
        layout.addWidget(key_input)
        layout.addWidget(code_label)
        layout.addWidget(code_input)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        ok_btn = DarkLinkButton("Activar")
        ok_btn.setMinimumSize(110, 32)
        cancel_btn = DarkLinkButton(get_text("cancel", self.current_language))
        cancel_btn.setMinimumSize(110, 32)
        
        def do_license():
            license_key = key_input.text().strip()
            code = code_input.text().strip()
            
            if not license_key:
                QMessageBox.warning(dialog, "❌", "Clave de licencia requerida")
                return
            
            success, msg = self.keyauth_validator.license_only(license_key, code)
            if success:
                QMessageBox.information(dialog, "✓", msg)
                # Start license verification thread
                if self.license_verification_thread is None:
                    self.license_verification_thread = LicenseVerificationThread(self.keyauth_validator)
                    self.license_verification_thread.license_invalid.connect(self.on_license_expired)
                    self.license_verification_thread.start()
                parent_dialog.close()
                dialog.close()
            else:
                QMessageBox.critical(dialog, "❌", get_text("error", self.current_language).format(msg=msg))
        
        ok_btn.clicked.connect(do_license)
        cancel_btn.clicked.connect(dialog.close)
        
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        dialog.setLayout(layout)
        dialog.exec()

    def create_launcher_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        
        add_btn = DarkLinkButton(get_text("add_btn", self.current_language))
        add_btn.clicked.connect(self.add_game)
        add_btn.setMinimumSize(115, 32)
        add_btn.setMaximumSize(115, 32)
        self.buttons_list.append(add_btn)
        
        refresh_btn = DarkLinkButton(get_text("refresh_btn_launcher", self.current_language))
        refresh_btn.clicked.connect(self.load_games)
        refresh_btn.setMinimumSize(115, 32)
        refresh_btn.setMaximumSize(115, 32)
        self.buttons_list.append(refresh_btn)
        
        delete_btn = DarkLinkButton(get_text("delete_btn", self.current_language))
        delete_btn.clicked.connect(self.delete_game)
        delete_btn.setMinimumSize(115, 32)
        delete_btn.setMaximumSize(115, 32)
        self.buttons_list.append(delete_btn)
        
        btn_layout.addStretch()
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(refresh_btn)
        btn_layout.addWidget(delete_btn)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        self.games_list = QListWidget()
        self.games_list.itemDoubleClicked.connect(self.launch_game)
        layout.addWidget(self.games_list)

        self.load_games()

        widget.setLayout(layout)
        return widget

    def create_optimizer_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        self.stats_label = QLabel(get_text("loading_system", self.current_language))
        self.stats_label.setStyleSheet(STATS_STYLE)
        layout.addWidget(self.stats_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumHeight(20)
        layout.addWidget(self.progress_bar)
        
        options_label = QLabel(get_text("optimization_options", self.current_language))
        options_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
        layout.addWidget(options_label)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: 2px solid rgba(106, 125, 232, 0.5);
                border-radius: 6px;
                background-color: rgba(20, 25, 35, 150);
            }
            QScrollBar:vertical {
                background-color: #0f1423;
                width: 14px;
                border: none;
                margin: 0px;
                padding: 0px;
            }
            QScrollBar::groove:vertical {
                background-color: #0f1423;
                width: 14px;
                border: none;
                margin: 0px;
                padding: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(0, 255, 136, 0.7);
                min-height: 20px;
                border: none;
                border-radius: 5px;
                margin: 3px 2px 3px 2px;
                padding: 0px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(0, 255, 136, 0.95);
            }
            QScrollBar::handle:vertical:pressed {
                background-color: #00ff88;
            }
            QScrollBar::sub-line:vertical {
                background: none;
                height: 0px;
                border: none;
            }
            QScrollBar::add-line:vertical {
                background: none;
                height: 0px;
                border: none;
            }
        """)
        
        options_widget = QWidget()
        options_layout = QVBoxLayout()
        options_layout.setContentsMargins(8, 8, 8, 8)
        options_layout.setSpacing(8)
        
        self.opt_checkboxes = {}
        
        def create_section(title, items):
            section_frame = QFrame()
            section_frame.setFrameShape(QFrame.Shape.Box)
            section_frame.setStyleSheet("""
                QFrame {
                    border: 1px solid rgba(106, 125, 232, 0.4);
                    border-radius: 6px;
                    background-color: rgba(15, 20, 30, 180);
                    padding: 8px;
                }
            """)
            section_layout = QVBoxLayout()
            section_layout.setContentsMargins(10, 10, 10, 10)
            section_layout.setSpacing(6)
            
            section_title = QLabel(title)
            section_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 14px; padding: 4px;")
            section_layout.addWidget(section_title)
            
            for key, label, default in items:
                checkbox = QCheckBox(label)
                checkbox.setChecked(default)
                checkbox.setStyleSheet("""
                    QCheckBox {
                        color: #ffffff;
                        font-family: Segoe UI;
                        font-size: 13px;
                        padding: 4px;
                    }
                    QCheckBox::indicator {
                        width: 20px;
                        height: 20px;
                    }
                    QCheckBox::indicator:checked {
                        background-color: #00ff88;
                        border: 1px solid #00ff88;
                    }
                """)
                self.opt_checkboxes[key] = checkbox
                section_layout.addWidget(checkbox)
            
            section_frame.setLayout(section_layout)
            return section_frame
        
        # Sección: Limpieza de Archivos
        cleanup_section = create_section(get_text("cleanup_files_section", self.current_language), [
            ('clean_cache', get_text("opt_clean_cache", self.current_language), True),
            ('clean_browser_data', get_text("opt_clean_browser_data", self.current_language), True),
            ('clean_windows_logs', get_text("opt_clean_windows_logs", self.current_language), True),
            ('clean_thumbnails', get_text("opt_clean_thumbnails", self.current_language), True),
            ('clean_windows_store_cache', get_text("opt_clean_windows_store_cache", self.current_language), False),
            ('clean_old_installer_files', get_text("opt_clean_old_installer_files", self.current_language), False),
            ('clean_event_logs', get_text("opt_clean_event_logs", self.current_language), False),
            ('prefetch_clean', get_text("opt_prefetch_clean", self.current_language), True),
            ('empty_recycle', get_text("opt_empty_recycle", self.current_language), True),
            ('clean_old_windows_updates', get_text("opt_clean_old_windows_updates", self.current_language), False),
            ('clean_old_restore_points', get_text("opt_clean_old_restore_points", self.current_language), False),
            ('clean_temp_folders_deep', get_text("opt_clean_temp_folders_deep", self.current_language), False),
            ('clean_old_driver_cache', get_text("opt_clean_old_driver_cache", self.current_language), False),
            ('clean_old_software_distribution', get_text("opt_clean_old_software_distribution", self.current_language), False),
            ('clean_old_windows_versions', get_text("opt_clean_old_windows_versions", self.current_language), False),
            ('optimize_disk_cleanup', get_text("opt_optimize_disk_cleanup", self.current_language), False),
        ])
        options_layout.addWidget(cleanup_section)
        
        # Sección: Optimización de Sistema
        system_section = create_section(get_text("system_optimization_section", self.current_language), [
            ('optimize_memory', get_text("opt_optimize_memory", self.current_language), True),
            ('optimize_page_file', get_text("opt_optimize_page_file", self.current_language), False),
            ('optimize_processor_scheduling', get_text("opt_optimize_processor_scheduling", self.current_language), False),
            ('optimize_disk_scheduling', get_text("opt_optimize_disk_scheduling", self.current_language), False),
            ('high_performance', get_text("opt_high_performance", self.current_language), False),
            ('disable_visual', get_text("opt_disable_visual", self.current_language), True),
            ('disable_visual_advanced', get_text("opt_disable_visual_advanced", self.current_language), False),
            ('disable_superfetch', get_text("opt_disable_superfetch", self.current_language), False),
            ('optimize_services', get_text("opt_optimize_services", self.current_language), False),
            ('optimize_memory_compression', get_text("opt_optimize_memory_compression", self.current_language), False),
            ('optimize_processor_affinity', get_text("opt_optimize_processor_affinity", self.current_language), False),
            ('optimize_processor_power', get_text("opt_optimize_processor_power", self.current_language), False),
            ('optimize_registry_cleanup', get_text("opt_optimize_registry_cleanup", self.current_language), False),
            ('disable_fast_startup', get_text("opt_disable_fast_startup", self.current_language), False),
            ('optimize_power_plan', get_text("opt_optimize_power_plan", self.current_language), False),
        ])
        options_layout.addWidget(system_section)
        
        # Sección: Red y Conectividad
        network_section = create_section(get_text("network_section", self.current_language), [
            ('network_optimize', get_text("opt_network_optimize", self.current_language), False),
            ('optimize_tcp_ip', get_text("opt_optimize_tcp_ip", self.current_language), False),
            ('dns_cache', get_text("opt_dns_cache", self.current_language), True),
            ('optimize_network_throttling', get_text("opt_optimize_network_throttling", self.current_language), False),
            ('optimize_network_adapter', get_text("opt_optimize_network_adapter", self.current_language), False),
            ('optimize_network_qos', get_text("opt_optimize_network_qos", self.current_language), False),
            ('optimize_network_latency', get_text("opt_optimize_network_latency", self.current_language), False),
        ])
        options_layout.addWidget(network_section)
        
        # Sección: Privacidad y Seguridad
        privacy_section = create_section(get_text("privacy_section", self.current_language), [
            ('disable_telemetry', get_text("opt_disable_telemetry", self.current_language), True),
            ('disable_windows_defender', get_text("opt_disable_windows_defender", self.current_language), False),
            ('disable_location_tracking', get_text("opt_disable_location_tracking", self.current_language), True),
            ('disable_advertising_id', get_text("opt_disable_advertising_id", self.current_language), True),
            ('disable_windows_tips', get_text("opt_disable_windows_tips", self.current_language), True),
            ('disable_windows_feedback', get_text("opt_disable_windows_feedback", self.current_language), True),
            ('disable_cortana', get_text("opt_disable_cortana", self.current_language), True),
            ('disable_background_apps', get_text("opt_disable_background_apps", self.current_language), True),
            ('disable_windows_smart_screen', get_text("opt_disable_windows_smart_screen", self.current_language), False),
            ('disable_windows_remote_assistance', get_text("opt_disable_windows_remote_assistance", self.current_language), False),
            ('disable_windows_cloud_sync', get_text("opt_disable_windows_cloud_sync", self.current_language), True),
            ('disable_windows_cloud_content', get_text("opt_disable_windows_cloud_content", self.current_language), True),
        ])
        options_layout.addWidget(privacy_section)
        
        # Sección: Procesos y Programas
        processes_section = create_section(get_text("processes_section", self.current_language), [
            ('kill_bloatware', get_text("opt_kill_bloatware", self.current_language), True),
            ('optimize_startup_programs', get_text("opt_optimize_startup_programs", self.current_language), False),
            ('disable_search_indexing', get_text("opt_disable_search_indexing", self.current_language), False),
            ('disable_update', get_text("opt_disable_update", self.current_language), False),
            ('disable_windows_error_reporting', get_text("opt_disable_windows_error_reporting", self.current_language), False),
            ('optimize_windows_search_index', get_text("opt_optimize_windows_search_index", self.current_language), False),
            ('disable_windows_automatic_maintenance', get_text("opt_disable_windows_automatic_maintenance", self.current_language), False),
        ])
        options_layout.addWidget(processes_section)
        
        # Sección: Gaming y Rendimiento
        gaming_section = create_section(get_text("gaming_section", self.current_language), [
            ('disable_game_bar', get_text("opt_disable_game_bar", self.current_language), True),
            ('aggressive', get_text("opt_aggressive", self.current_language), False),
            ('optimize_gpu_performance', get_text("opt_optimize_gpu_performance", self.current_language), False),
        ])
        options_layout.addWidget(gaming_section)
        
        # Sección: Interfaz y Experiencia
        ui_section = create_section(get_text("ui_section", self.current_language), [
            ('disable_windows_notifications', get_text("opt_disable_windows_notifications", self.current_language), True),
            ('disable_windows_animation', get_text("opt_disable_windows_animation", self.current_language), False),
            ('disable_system_sounds', get_text("opt_disable_system_sounds", self.current_language), False),
            ('disable_windows_spotlight', get_text("opt_disable_windows_spotlight", self.current_language), True),
            ('disable_windows_ink_workspace', get_text("opt_disable_windows_ink_workspace", self.current_language), False),
            ('disable_windows_timeline', get_text("opt_disable_windows_timeline", self.current_language), True),
            ('disable_windows_activity_history', get_text("opt_disable_windows_activity_history", self.current_language), True),
            ('disable_windows_shared_experiences', get_text("opt_disable_windows_shared_experiences", self.current_language), True),
        ])
        options_layout.addWidget(ui_section)
        
        # Sección: Windows Update
        update_section = create_section(get_text("update_section", self.current_language), [
            ('disable_windows_update_auto_restart', get_text("opt_disable_windows_update_auto_restart", self.current_language), False),
        ])
        options_layout.addWidget(update_section)
        
        options_widget.setLayout(options_layout)
        scroll.setWidget(options_widget)
        scroll.setMinimumHeight(500)
        scroll.setMaximumHeight(550)
        layout.addWidget(scroll)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        
        refresh_btn = DarkLinkButton(get_text("refresh_stats", self.current_language))
        refresh_btn.clicked.connect(self.refresh_stats)
        refresh_btn.setMinimumSize(170, 45)
        refresh_btn.setMaximumSize(170, 45)
        self.buttons_list.append(refresh_btn)
        
        optimize_btn = DarkLinkButton(get_text("optimize_pc", self.current_language))
        optimize_btn.clicked.connect(self.optimize_pc)
        optimize_btn.setMinimumSize(170, 45)
        optimize_btn.setMaximumSize(170, 45)
        self.buttons_list.append(optimize_btn)
        
        game_optimize_btn = DarkLinkButton(get_text("gaming_mode", self.current_language))
        game_optimize_btn.clicked.connect(self.optimize_gaming)
        game_optimize_btn.setMinimumSize(170, 45)
        game_optimize_btn.setMaximumSize(170, 45)
        self.buttons_list.append(game_optimize_btn)
        
        btn_layout.addStretch()
        btn_layout.addWidget(refresh_btn)
        btn_layout.addWidget(optimize_btn)
        btn_layout.addWidget(game_optimize_btn)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        self.refresh_stats()
        widget.setLayout(layout)
        return widget

    def create_searcher_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        search_layout = QHBoxLayout()
        search_layout.setSpacing(6)
        search_layout.setContentsMargins(0, 0, 0, 0)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(get_text("ask_something", self.current_language))
        self.search_input.setMaximumHeight(32)
        self.search_input.setMinimumHeight(32)
        self.search_input.returnPressed.connect(self.search)
        
        search_btn = DarkLinkButton(get_text("search_btn", self.current_language))
        search_btn.clicked.connect(self.search)
        search_btn.setMinimumSize(100, 32)
        search_btn.setMaximumSize(100, 32)
        self.buttons_list.append(search_btn)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)

        layout.addLayout(search_layout)

        auto_layout = QHBoxLayout()
        auto_layout.setSpacing(6)
        auto_layout.setContentsMargins(0, 0, 0, 0)
        
        optimize_btn = DarkLinkButton(get_text("optimize_btn", self.current_language))
        optimize_btn.clicked.connect(self.auto_optimize)
        optimize_btn.setMinimumSize(90, 32)
        optimize_btn.setMaximumSize(90, 32)
        self.buttons_list.append(optimize_btn)
        
        related_btn = DarkLinkButton(get_text("related_btn", self.current_language))
        related_btn.clicked.connect(self.auto_related)
        related_btn.setMinimumSize(90, 32)
        related_btn.setMaximumSize(90, 32)
        self.buttons_list.append(related_btn)
        
        trending_btn = DarkLinkButton(get_text("trending_btn", self.current_language))
        trending_btn.clicked.connect(self.auto_trending)
        trending_btn.setMinimumSize(90, 32)
        trending_btn.setMaximumSize(90, 32)
        self.buttons_list.append(trending_btn)
        
        chrome_btn = DarkLinkButton(get_text("chrome_search", self.current_language))
        chrome_btn.clicked.connect(self.auto_chrome)
        chrome_btn.setMinimumSize(90, 32)
        chrome_btn.setMaximumSize(90, 32)
        self.buttons_list.append(chrome_btn)
        
        auto_layout.addStretch()
        auto_layout.addWidget(optimize_btn)
        auto_layout.addWidget(related_btn)
        auto_layout.addWidget(trending_btn)
        auto_layout.addWidget(chrome_btn)
        auto_layout.addStretch()
        
        layout.addLayout(auto_layout)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setStyleSheet("""
            QTextEdit {
                background: rgba(20, 20, 50, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 6px;
                font-family: Consolas, Monaco;
                font-size: 9px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.result_text)

        widget.setLayout(layout)
        return widget

    def create_chrome_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        search_layout = QHBoxLayout()
        search_layout.setSpacing(6)
        search_layout.setContentsMargins(0, 0, 0, 0)
        self.chrome_search_input = QLineEdit()
        self.chrome_search_input.setPlaceholderText("Buscar con Chrome...")
        self.chrome_search_input.setMaximumHeight(32)
        self.chrome_search_input.setMinimumHeight(32)
        self.chrome_search_input.returnPressed.connect(self.chrome_search)
        
        chrome_search_btn = DarkLinkButton("🔍 Buscar")
        chrome_search_btn.clicked.connect(self.chrome_search)
        chrome_search_btn.setMinimumSize(100, 32)
        chrome_search_btn.setMaximumSize(100, 32)
        self.buttons_list.append(chrome_search_btn)
        
        search_layout.addWidget(self.chrome_search_input)
        search_layout.addWidget(chrome_search_btn)

        layout.addLayout(search_layout)

        mode_layout = QHBoxLayout()
        mode_layout.setSpacing(6)
        mode_layout.setContentsMargins(0, 0, 0, 0)
        
        fast_btn = DarkLinkButton("⚡ Rápido")
        fast_btn.clicked.connect(self.chrome_fast_search)
        fast_btn.setMinimumSize(110, 32)
        fast_btn.setMaximumSize(110, 32)
        self.buttons_list.append(fast_btn)
        
        deep_btn = DarkLinkButton("🔎 Profundo")
        deep_btn.clicked.connect(self.chrome_deep_search)
        deep_btn.setMinimumSize(110, 32)
        deep_btn.setMaximumSize(110, 32)
        self.buttons_list.append(deep_btn)
        
        mode_layout.addStretch()
        mode_layout.addWidget(fast_btn)
        mode_layout.addWidget(deep_btn)
        mode_layout.addStretch()
        
        layout.addLayout(mode_layout)

        self.chrome_result_text = QTextEdit()
        self.chrome_result_text.setReadOnly(True)
        self.chrome_result_text.setStyleSheet("""
            QTextEdit {
                background: rgba(20, 20, 50, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 6px;
                font-family: Consolas, Monaco;
                font-size: 9px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.chrome_result_text)

        widget.setLayout(layout)
        return widget

    def create_youtube_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        search_layout = QHBoxLayout()
        search_layout.setSpacing(6)
        search_layout.setContentsMargins(0, 0, 0, 0)
        
        self.youtube_url_input = QLineEdit()
        self.youtube_url_input.setPlaceholderText(get_text("youtube_link_placeholder", self.current_language))
        self.youtube_url_input.setMaximumHeight(32)
        self.youtube_url_input.setMinimumHeight(32)
        
        download_btn = DarkLinkButton("📥 Descargar")
        download_btn.clicked.connect(self.download_youtube)
        download_btn.setMinimumSize(100, 32)
        download_btn.setMaximumSize(100, 32)
        self.buttons_list.append(download_btn)
        
        search_layout.addWidget(self.youtube_url_input)
        search_layout.addWidget(download_btn)
        layout.addLayout(search_layout)

        self.youtube_progress_label = QLabel(get_text("waiting_link", self.current_language))
        self.youtube_progress_label.setStyleSheet("""
            color: #FFD700;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 10px;
        """)
        layout.addWidget(self.youtube_progress_label)

        self.youtube_progress_bar = QProgressBar()
        self.youtube_progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 4px;
                background: rgba(20, 20, 50, 220);
                text-align: center;
                color: #00ff88;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2);
            }
        """)
        self.youtube_progress_bar.setMaximumHeight(20)
        layout.addWidget(self.youtube_progress_bar)

        info_layout = QHBoxLayout()
        info_layout.setSpacing(6)
        
        open_folder_btn = DarkLinkButton("📁 Abrir Carpeta")
        open_folder_btn.clicked.connect(self.open_youtube_folder)
        open_folder_btn.setMinimumSize(110, 32)
        open_folder_btn.setMaximumSize(110, 32)
        self.buttons_list.append(open_folder_btn)
        
        info_layout.addStretch()
        info_layout.addWidget(open_folder_btn)
        info_layout.addStretch()
        layout.addLayout(info_layout)

        self.youtube_files_list = QListWidget()
        self.youtube_files_list.setStyleSheet("""
            QListWidget {
                background: rgba(20, 20, 50, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 6px;
                font-family: Consolas, Monaco;
                font-size: 10px;
            }
            QListWidget::item:selected {
                background: rgba(102, 126, 234, 0.4);
            }
        """)
        self.youtube_files_list.itemDoubleClicked.connect(self.play_youtube_video)
        layout.addWidget(self.youtube_files_list)

        play_layout = QHBoxLayout()
        play_layout.setSpacing(6)
        
        play_btn = DarkLinkButton("▶️ Reproducir")
        play_btn.clicked.connect(self.play_youtube_video)
        play_btn.setMinimumSize(110, 32)
        play_btn.setMaximumSize(110, 32)
        self.buttons_list.append(play_btn)
        
        play_layout.addStretch()
        play_layout.addWidget(play_btn)
        play_layout.addStretch()
        layout.addLayout(play_layout)

        widget.setLayout(layout)
        self.youtube_download_thread = None
        self.refresh_youtube_files()
        return widget

    def download_youtube(self):
        url = self.youtube_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "⚠️", get_text("enter_youtube_link", self.current_language))
            return
        
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        if "youtube" not in url.lower() and "youtu.be" not in url.lower():
            QMessageBox.warning(self, "⚠️", get_text("enter_valid_youtube", self.current_language))
            return
        
        self.youtube_progress_label.setText(get_text("downloading", self.current_language))
        self.youtube_progress_bar.setValue(0)
        
        self.youtube_download_thread = YouTubeDownloadThread(url, self.youtube_folder)
        self.youtube_download_thread.progress_updated.connect(self.update_youtube_progress)
        self.youtube_download_thread.download_finished.connect(self.on_youtube_download_finished)
        self.youtube_download_thread.start()
    
    def update_youtube_progress(self, message):
        self.youtube_progress_label.setText(message)
    
    def on_youtube_download_finished(self, file_path, success):
        if success:
            self.youtube_progress_label.setText(f"✓ Descargado: {os.path.basename(file_path)}")
            self.youtube_progress_bar.setValue(100)
            self.refresh_youtube_files()
        else:
            self.youtube_progress_label.setText(get_text("download_error", self.current_language))
            self.youtube_progress_bar.setValue(0)
    
    def refresh_youtube_files(self):
        self.youtube_files_list.clear()
        if os.path.exists(self.youtube_folder):
            mp4_files = [f for f in os.listdir(self.youtube_folder) if f.endswith('.mp4')]
            for file in mp4_files:
                self.youtube_files_list.addItem(f"📹 {file}")
    
    def open_youtube_folder(self):
        os.makedirs(self.youtube_folder, exist_ok=True)
        if os.name == 'nt':
            os.startfile(self.youtube_folder)
        else:
            os.system(f"xdg-open '{self.youtube_folder}'")
    
    def play_youtube_video(self):
        current_item = self.youtube_files_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "⚠️", "Selecciona un video para reproducir")
            return
        
        video_name = current_item.text().replace("📹 ", "")
        video_path = os.path.join(self.youtube_folder, video_name)
        
        if os.path.exists(video_path):
            if os.name == 'nt':
                os.startfile(video_path)
            else:
                os.system(f"xdg-open '{video_path}'")
        else:
            QMessageBox.warning(self, "❌", get_text("file_not_found", self.current_language))

    def create_music_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        download_layout = QHBoxLayout()
        download_layout.setSpacing(6)
        download_layout.setContentsMargins(0, 0, 0, 0)
        
        self.music_url_input = QLineEdit()
        self.music_url_input.setPlaceholderText(get_text("music_link_placeholder", self.current_language))
        self.music_url_input.setMaximumHeight(32)
        self.music_url_input.setMinimumHeight(32)
        
        download_music_btn = DarkLinkButton("📥 Descargar MP3")
        download_music_btn.clicked.connect(self.download_music)
        download_music_btn.setMinimumSize(120, 32)
        download_music_btn.setMaximumSize(120, 32)
        self.buttons_list.append(download_music_btn)
        
        download_layout.addWidget(self.music_url_input)
        download_layout.addWidget(download_music_btn)
        layout.addLayout(download_layout)

        # Nuevo QLabel para mostrar mensajes de progreso de la descarga
        self.music_status_label = QLabel(get_text("waiting_link", self.current_language))
        self.music_status_label.setStyleSheet("""
            color: #FFD700;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 10px;
            padding: 5px;
        """)
        self.music_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.music_status_label)

        self.music_progress_bar = QProgressBar()
        self.music_progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 4px;
                background: rgba(20, 20, 50, 220);
                text-align: center;
                color: #00ff88;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2);
            }
        """)
        self.music_progress_bar.setMaximumHeight(20)
        layout.addWidget(self.music_progress_bar)

        info_layout = QHBoxLayout()
        info_layout.setSpacing(6)
        
        open_music_folder_btn = DarkLinkButton("📁 Abrir Carpeta")
        open_music_folder_btn.clicked.connect(self.open_music_folder)
        open_music_folder_btn.setMinimumSize(110, 32)
        open_music_folder_btn.setMaximumSize(110, 32)
        self.buttons_list.append(open_music_folder_btn)
        
        refresh_music_btn = DarkLinkButton("🔄 Actualizar")
        refresh_music_btn.clicked.connect(self.refresh_music_files)
        refresh_music_btn.setMinimumSize(110, 32)
        refresh_music_btn.setMaximumSize(110, 32)
        self.buttons_list.append(refresh_music_btn)
        
        self.automusic_checkbox = QCheckBox(get_text("auto_music", self.current_language))
        self.automusic_checkbox.setStyleSheet("""
            QCheckBox {
                color: #00ff88;
                font-weight: bold;
                font-family: Segoe UI;
                font-size: 10px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
        """)
        self.automusic_checkbox.stateChanged.connect(self.toggle_automusic)
        
        info_layout.addStretch()
        info_layout.addWidget(open_music_folder_btn)
        info_layout.addWidget(refresh_music_btn)
        info_layout.addWidget(self.automusic_checkbox)
        info_layout.addStretch()
        layout.addLayout(info_layout)

        # Nuevo QHBoxLayout para el GIF y la lista de canciones
        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        # Lista de canciones (antes estaba en layout.addWidget(self.music_files_list))
        self.music_files_list = QListWidget()
        self.music_files_list.setStyleSheet("""
            QListWidget {
                background: rgba(20, 20, 50, 220);
                color: #00ff88;
                border: 1px solid rgba(106, 125, 232, 0.4);
                border-radius: 6px;
                font-family: Consolas, Monaco;
                font-size: 10px;
            }
            QListWidget::item:selected {
                background: rgba(102, 126, 234, 0.4);
            }
        """)
        self.music_files_list.itemDoubleClicked.connect(self.play_music)
        content_layout.addWidget(self.music_files_list, 3) # Factor de estiramiento 3 para la lista de canciones (más ancha)

        layout.addLayout(content_layout)

        self.player_widget = VideoPlayerWidget()
        self.player_widget.next_track_callback = self.play_next_music
        layout.addWidget(self.player_widget)

        # GIF (movido aquí, debajo del player_widget)
        self.music_progress_label = QLabel()
        self.music_progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.music_progress_label.setStyleSheet("""
            color: #ffffff;
            font-size: 14px;
            padding: 5px;
        """)
        gif_path = get_gif_path()
        if not os.path.exists(gif_path):
            # Debug: imprimir información si no se encuentra
            try:
                debug_info = f"GIF no encontrado. Buscado en: {gif_path}"
                if hasattr(sys, '_MEIPASS'):
                    debug_info += f" | _MEIPASS: {sys._MEIPASS}"
                print(debug_info)
            except:
                pass
        self.movie = QMovie(gif_path)
        if self.movie.isValid():
            self.music_progress_label.setMovie(self.movie)
            self.movie.start()
            self.music_progress_label.setFixedSize(700, 250) # Ajusta el tamaño para que sea aún más ancho
        else:
            self.music_progress_label.setText(f"Error al cargar el GIF: {gif_path}")
        self.music_progress_label.setStyleSheet("""
            color: #ffffff;
            font-size: 14px;
            padding: 5px;
            border-radius: 10px; /* Bordes redondeados */
            background-color: rgba(20, 20, 50, 200); /* Un poco de fondo para que se noten los bordes */
        """)
        layout.addWidget(self.music_progress_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Mensaje informativo sobre versión PRO (movido al final)
        info_label_premium = QLabel("💎 Recuerda que estas opciones son de pago")
        info_label_premium.setStyleSheet("""
            color: #667eea;
            font-family: Segoe UI;
            font-size: 11px;
            padding: 8px;
            margin: 4px;
            border: 1px solid rgba(102, 126, 234, 0.3);
            border-radius: 4px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(102, 126, 234, 0.1), stop:1 rgba(118, 75, 162, 0.1));
        """)
        info_label_premium.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label_premium)

        widget.setLayout(layout)
        self.music_download_thread = None
        self.refresh_music_files()
        return widget
    
    def create_contact_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)
        
        title = QLabel(get_text("send_message", self.current_language))
        title.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 14px;
            margin-bottom: 10px;
        """)
        layout.addWidget(title)
        
        form_layout = QVBoxLayout()
        form_layout.setSpacing(8)
        
        nombre_label = QLabel(get_text("name_label", self.current_language))
        nombre_label.setStyleSheet("color: #00ff88; font-weight: bold; font-family: Segoe UI;")
        nombre_input = QLineEdit()
        nombre_input.setPlaceholderText(get_text("name_placeholder", self.current_language))
        nombre_input.setMaximumHeight(32)
        nombre_input.setStyleSheet("""
            QLineEdit {
                background-color: rgba(30, 30, 60, 200);
                border: 1px solid rgba(106, 125, 232, 0.3);
                border-radius: 4px;
                color: #00ff88;
                padding: 6px;
                font-family: Segoe UI;
            }
            QLineEdit:focus {
                border: 1px solid rgba(106, 125, 232, 0.6);
            }
        """)
        
        email_label = QLabel(get_text("email_label", self.current_language))
        email_label.setStyleSheet("color: #00ff88; font-weight: bold; font-family: Segoe UI;")
        email_input = QLineEdit()
        email_input.setPlaceholderText(get_text("email_placeholder", self.current_language))
        email_input.setMaximumHeight(32)
        email_input.setStyleSheet(nombre_input.styleSheet())
        
        asunto_label = QLabel(get_text("subject_label", self.current_language))
        asunto_label.setStyleSheet("color: #00ff88; font-weight: bold; font-family: Segoe UI;")
        asunto_input = QLineEdit()
        asunto_input.setPlaceholderText(get_text("subject_placeholder", self.current_language))
        asunto_input.setMaximumHeight(32)
        asunto_input.setStyleSheet(nombre_input.styleSheet())
        
        mensaje_label = QLabel("💬 Mensaje:")
        mensaje_label.setStyleSheet("color: #00ff88; font-weight: bold; font-family: Segoe UI;")
        mensaje_input = QTextEdit()
        mensaje_input.setPlaceholderText(get_text("write_message", self.current_language))
        mensaje_input.setMinimumHeight(120)
        mensaje_input.setStyleSheet("""
            QTextEdit {
                background-color: rgba(30, 30, 60, 200);
                border: 1px solid rgba(106, 125, 232, 0.3);
                border-radius: 4px;
                color: #00ff88;
                padding: 6px;
                font-family: Segoe UI;
            }
            QTextEdit:focus {
                border: 1px solid rgba(106, 125, 232, 0.6);
            }
        """)
        
        form_layout.addWidget(nombre_label)
        form_layout.addWidget(nombre_input)
        form_layout.addWidget(email_label)
        form_layout.addWidget(email_input)
        form_layout.addWidget(asunto_label)
        form_layout.addWidget(asunto_input)
        form_layout.addWidget(mensaje_label)
        form_layout.addWidget(mensaje_input)
        
        layout.addLayout(form_layout)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        
        send_btn = DarkLinkButton(get_text("send_btn", self.current_language))
        send_btn.clicked.connect(lambda: self.send_discord_message(
            nombre_input.text(),
            email_input.text(),
            asunto_input.text(),
            mensaje_input.toPlainText()
        ))
        send_btn.setMinimumSize(130, 36)
        
        clear_btn = DarkLinkButton("🗑️ Limpiar")
        clear_btn.clicked.connect(lambda: [
            nombre_input.clear(),
            email_input.clear(),
            asunto_input.clear(),
            mensaje_input.clear()
        ])
        clear_btn.setMinimumSize(100, 36)
        
        btn_layout.addStretch()
        btn_layout.addWidget(send_btn)
        btn_layout.addWidget(clear_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        gif_label = QLabel()
        gif_path = get_asset_path("darklinca_services_2.gif")
        gif_movie = QMovie(gif_path)
        if gif_movie.isValid():
            gif_label.setMovie(gif_movie)
            gif_movie.start()
            gif_label.setFixedWidth(700)
            gif_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(gif_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        
        copyright_label = QLabel("© DarKlinca Services - Desarrollado por DarKlinca Services")
        copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copyright_label.setStyleSheet("""
            color: #888888;
            font-family: Segoe UI;
            font-size: 9px;
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid rgba(106, 125, 232, 0.2);
        """)
        layout.addWidget(copyright_label)
        
        widget.setLayout(layout)
        return widget

    def download_music(self):
        url = self.music_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "⚠️", get_text("enter_youtube_link", self.current_language))
            return
        
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        if "youtube" not in url.lower() and "youtu.be" not in url.lower():
            QMessageBox.warning(self, "⚠️", get_text("enter_valid_youtube", self.current_language))
            return
        
        self.music_progress_bar.setValue(0)
        
        self.music_download_thread = MusicDownloadThread(url, self.music_folder)
        self.music_download_thread.progress_updated.connect(self.update_music_progress)
        self.music_download_thread.download_finished.connect(self.on_music_download_finished)
        self.music_download_thread.start()
    
    def update_music_progress(self, message):
        self.music_status_label.setText(message) # Actualizar el nuevo QLabel de estado
    
    def on_music_download_finished(self, file_path, success):
        if success:
            self.music_status_label.setText(f"✓ Descargado: {os.path.basename(file_path)}") # Actualizar el nuevo QLabel de estado
            self.music_progress_bar.setValue(100)
            self.refresh_music_files()
            self.music_url_input.clear()
        else:
            self.music_status_label.setText(get_text("download_error", self.current_language)) # Actualizar el nuevo QLabel de estado
            self.music_progress_bar.setValue(0)
    
    def refresh_music_files(self):
        self.music_files_list.clear()
        try:
            os.makedirs(self.music_folder, exist_ok=True)
            mp3_files = [f for f in os.listdir(self.music_folder) if f.endswith('.mp3')]
            mp3_files.sort()
            for file in mp3_files:
                self.music_files_list.addItem(f"🎵 {file}")
        except Exception as e:
            print(f"Error al actualizar archivos de música: {e}")

    def open_music_folder(self):
        os.makedirs(self.music_folder, exist_ok=True)
        if os.name == 'nt':
            os.startfile(self.music_folder)
        else:
            os.system(f"xdg-open '{self.music_folder}'")
    
    def play_music(self):
        current_item = self.music_files_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "⚠️", get_text("select_song", self.current_language))
            return
        
        music_name = current_item.text().replace("🎵 ", "")
        music_path = os.path.join(self.music_folder, music_name)
        
        if os.path.exists(music_path):
            self.player_widget.set_source(music_path)
            self.player_widget.play_media()
            self.player_widget.wave_timer.start()
        else:
            QMessageBox.warning(self, "❌", get_text("file_not_found", self.current_language))
    
    def play_next_music(self):
        current_index = self.music_files_list.currentRow()
        if current_index == -1:
            return
        
        next_index = current_index + 1
        if next_index >= self.music_files_list.count():
            next_index = 0
        
        self.music_files_list.setCurrentRow(next_index)
        self.play_music()
    
    def toggle_automusic(self):
        self.player_widget.automusic_enabled = self.automusic_checkbox.isChecked()
    
    def get_message_log_file(self):
        app_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(app_dir, ".message_log.json")
    
    def check_message_limit(self):
        log_file = self.get_message_log_file()
        today = str(datetime.date.today())
        
        if not os.path.exists(log_file):
            return True, None
        
        try:
            with open(log_file, 'r') as f:
                data = json.load(f)
                messages = data.get("messages", [])
                
                today_messages = [m for m in messages if m.get("date") == today]
                
                if today_messages:
                    last_msg = today_messages[-1]
                    return False, last_msg.get("time", "")
                return True, None
        except Exception as e:
            print(f"Error verificando límite: {e}")
            return True, None
    
    def get_message_hash(self, email, asunto, mensaje):
        import hashlib
        combined = f"{email}|{asunto}|{mensaje}".encode('utf-8')
        return hashlib.sha256(combined).hexdigest()
    
    def is_duplicate_message(self, email, asunto, mensaje):
        log_file = self.get_message_log_file()
        msg_hash = self.get_message_hash(email, asunto, mensaje)
        
        if not os.path.exists(log_file):
            return False
        
        try:
            with open(log_file, 'r') as f:
                data = json.load(f)
                messages = data.get("messages", [])
                
                for msg in messages:
                    if msg.get("hash") == msg_hash:
                        return True
                return False
        except Exception as e:
            print(f"Error verificando duplicados: {e}")
            return False
    
    def record_message_sent(self, email, asunto, mensaje, webhook_response=True):
        log_file = self.get_message_log_file()
        today = str(datetime.date.today())
        now = datetime.datetime.now().isoformat()
        
        try:
            data = {"messages": []}
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    try:
                        data = json.load(f)
                    except:
                        data = {"messages": []}
            
            msg_hash = self.get_message_hash(email, asunto, mensaje)
            
            new_message = {
                "date": today,
                "time": now,
                "email": email,
                "asunto": asunto[:50],
                "hash": msg_hash,
                "success": webhook_response
            }
            
            if "messages" not in data:
                data["messages"] = []
            
            data["messages"].append(new_message)
            
            with open(log_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error registrando mensaje: {e}")
    
    def send_discord_message(self, nombre, email, asunto, mensaje):
        if not nombre or not email or not asunto or not mensaje:
            QMessageBox.warning(self, "⚠️", "Por favor completa todos los campos")
            return
        
        if not email or "@" not in email:
            QMessageBox.warning(self, "⚠️", get_text("enter_valid_email", self.current_language))
            return
        
        can_send, last_time = self.check_message_limit()
        if not can_send:
            last_time_formatted = last_time.replace("T", " ").split(".")[0] if last_time else "desconocida"
            QMessageBox.warning(self, get_text("daily_limit", self.current_language), 
                get_text("limit_message", self.current_language).format(time=last_time_formatted))
            return
        
        if self.is_duplicate_message(email, asunto, mensaje):
            QMessageBox.warning(self, "⚠️ Mensaje Duplicado", 
                "Ya has enviado este mensaje antes.\nPor favor, intenta con un mensaje diferente.")
            return
        
        webhook_url = "https://discordapp.com/api/webhooks/1436696801003704451/CikVGBze_0A_MTFoynEUZxcdFmc4HIbYQxR83x4NDMmHk5mk0gdgto5j9Vr6orNHFVNr"
        
        embed = {
            "title": f"📬 Nuevo Mensaje - {asunto}",
            "description": mensaje,
            "color": 6643839,
            "fields": [
                {
                    "name": "👤 Nombre",
                    "value": nombre,
                    "inline": True
                },
                {
                    "name": "📧 Email",
                    "value": email,
                    "inline": True
                },
                {
                    "name": "📝 Asunto",
                    "value": asunto,
                    "inline": False
                }
            ],
            "footer": {
                "text": "DarKlinca Services"
            }
        }
        
        data = {"embeds": [embed]}
        
        try:
            response = requests.post(webhook_url, json=data, timeout=5)
            if response.status_code == 204:
                self.record_message_sent(email, asunto, mensaje, True)
                QMessageBox.information(self, "✓", get_text("message_sent", self.current_language))
            else:
                self.record_message_sent(email, asunto, mensaje, False)
                QMessageBox.warning(self, "❌", get_text("send_error", self.current_language).format(code=response.status_code))
        except Exception as e:
            self.record_message_sent(email, asunto, mensaje, False)
            QMessageBox.critical(self, "❌", get_text("connection_error", self.current_language).format(error=str(e)))

    def load_games(self):
        self.games_list.clear()
        for game in self.launcher.get_games():
            item = QListWidgetItem(f"🎮 {game['name']}")
            self.games_list.addItem(item)

    def add_game(self):
        name, ok = QInputDialog.getText(self, get_text("game_name_dialog", self.current_language), get_text("enter_game_name", self.current_language))
        if not ok or not name:
            return
        
        # Cancelar búsqueda anterior si existe
        if hasattr(self, 'search_thread') and self.search_thread and self.search_thread.isRunning():
            self.search_thread.cancel()
            self.search_thread.wait(1000)
        
        self.show_searching_dialog(get_text("searching_exe", self.current_language).format(name=name))
        self.game_name_to_add = name
        self.search_thread = GameSearchThread(self.launcher, name)
        self.search_thread.results_ready.connect(self.on_game_search_results)
        self.search_thread.error_occurred.connect(self.on_game_search_error)
        self.search_thread.finished.connect(self.hide_searching_dialog)
        self.search_thread.start()
    
    def on_game_search_results(self, found_games):
        self.hide_searching_dialog()
        name = getattr(self, 'game_name_to_add', '')
        
        if found_games:
            file_path = self.show_game_selection_dialog(name, found_games)
            if file_path:
                self.launcher.add_game(name, file_path)
                self.load_games()
                self.particles.create_effect(self.width() // 2, self.height() // 2, 25, QColor(100, 255, 100))
        else:
            reply = QMessageBox.question(
                self,
                get_text("no_results_found", self.current_language),
                get_text("no_exe_found", self.current_language).format(name=name),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                file_path, _ = QFileDialog.getOpenFileName(
                    self, get_text("select_game_manually", self.current_language), "", get_text("executables_filter", self.current_language)
                )
                if file_path:
                    self.launcher.add_game(name, file_path)
                    self.load_games()
                    self.particles.create_effect(self.width() // 2, self.height() // 2, 25, QColor(100, 255, 100))
    
    def on_game_search_error(self, error_message):
        self.hide_searching_dialog()
        QMessageBox.warning(self, get_text("search_error", self.current_language), error_message)
    
    def show_game_selection_dialog(self, game_name, found_games):
        text = get_text("files_found", self.current_language).format(count=len(found_games), name=game_name) + "\n\n"
        for i, (path, filename, score) in enumerate(found_games, 1):
            text += f"{i}. {filename} ({int(score*100)}%)\n"
        text += "\n" + get_text("which_to_use", self.current_language)
        
        dialog = QMessageBox(self)
        dialog.setWindowTitle(get_text("select_file_dialog", self.current_language))
        dialog.setText(text)
        
        buttons = {}
        for path, filename, score in found_games:
            btn = dialog.addButton(f"{filename}", QMessageBox.ButtonRole.AcceptRole)
            buttons[btn] = path
        
        dialog.addButton(get_text("search_manually", self.current_language), QMessageBox.ButtonRole.RejectRole)
        dialog.addButton(get_text("cancel", self.current_language), QMessageBox.ButtonRole.DestructiveRole)
        
        dialog.exec()
        clicked = dialog.clickedButton()
        
        if clicked and clicked.text() == get_text("search_manually", self.current_language):
                file_path, _ = QFileDialog.getOpenFileName(
                    self, get_text("select_game_manually", self.current_language), "", get_text("executables_filter", self.current_language)
                )
         
        
        return None
    
    def show_searching_dialog(self, message):
        try:
            if hasattr(self, 'search_dialog') and self.search_dialog:
                self.search_dialog.close()
        except:
            pass
        
        self.search_dialog = QMessageBox(self)
        self.search_dialog.setWindowTitle("Buscando")
        self.search_dialog.setText(message + "\n\nPor favor espera...")
        self.search_dialog.setStandardButtons(QMessageBox.StandardButton.NoButton)
        self.search_dialog.setWindowModality(Qt.WindowModality.NonModal)
        self.search_dialog.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint)
        self.search_dialog.show()
        QApplication.processEvents()
    
    def hide_searching_dialog(self):
        try:
            if hasattr(self, 'search_dialog') and self.search_dialog:
                self.search_dialog.close()
                self.search_dialog.deleteLater()
                self.search_dialog = None
                QApplication.processEvents()
        except:
            pass

    def launch_game(self, item):
        index = self.games_list.row(item)
        if self.launcher.launch_game(index):
            self.particles.create_effect(self.width() // 2, self.height() // 2, 40, QColor(100, 200, 255))
            QMessageBox.information(self, "✓", "¡Iniciado!")
        else:
            QMessageBox.warning(self, "✗", "Error")

    def delete_game(self):
        current = self.games_list.currentRow()
        if current >= 0:
            self.launcher.delete_game(current)
            self.load_games()

    def refresh_stats(self):
        from optimizer import AdvancedOptimizer
        optimizer = AdvancedOptimizer()
        stats = optimizer.get_system_stats()
        
        if stats:
            stats_text = (
                f"💾 Memoria: {stats.get('memory_percent', 0):.1f}% | "
                f"CPU: {stats.get('cpu_percent', 0):.1f}% | "
                f"Disco: {stats.get('disk_percent', 0):.1f}% | "
                f"Procesos: {stats.get('process_count', 0)}"
            )
            self.stats_label.setText(stats_text)
            self.progress_bar.setValue(0)
        else:
            self.stats_label.setText(get_text("stats_error", self.current_language))

    def optimize_pc(self):
        options = {key: checkbox.isChecked() for key, checkbox in self.opt_checkboxes.items()}
        self.opt_thread = PCOptimizerThread(options)
        self.opt_thread.progress_updated.connect(self.progress_bar.setValue)
        self.opt_thread.result_updated.connect(self.stats_label.setText)
        self.opt_thread.start()
    
    def optimize_gaming(self):
        game_options = {
            'aggressive_cleanup': self.opt_checkboxes.get('aggressive', QCheckBox()).isChecked(),
            'max_performance': self.opt_checkboxes.get('high_performance', QCheckBox()).isChecked(),
            'disable_background': self.opt_checkboxes.get('kill_bloatware', QCheckBox()).isChecked(),
            'network_optimize': self.opt_checkboxes.get('network_optimize', QCheckBox()).isChecked(),
            'memory_optimize': self.opt_checkboxes.get('optimize_memory', QCheckBox()).isChecked(),
            'gpu_optimize': True,
            'cpu_priority': True
        }
        
        self.opt_thread = GameOptimizerThread("Gaming Mode", game_options)
        self.opt_thread.progress_updated.connect(self.progress_bar.setValue)
        self.opt_thread.result_updated.connect(self.stats_label.setText)
        self.opt_thread.start()

    def search(self):
        query = self.search_input.text().strip()
        if not query:
            return

        self.result_text.setText("🔄 Buscando en la web...")
        self.search_thread = SearchThread(query)
        self.search_thread.result_ready.connect(self.on_search_result)
        self.search_thread.error_occurred.connect(self.on_search_error)
        self.search_thread.start()

    def on_search_result(self, result):
        self.result_text.setText(result)
        self.particles.create_effect(self.width() // 2, self.height() // 2, 35, QColor(100, 255, 150))

    def on_search_error(self, error):
        self.result_text.setText(error)

    def auto_optimize(self):
        query = self.search_input.text().strip()
        if not query:
            self.result_text.setText(get_text("enter_search_term", self.current_language))
            return
        
        self.result_text.setText(get_text("optimizing_search", self.current_language))
        self.auto_thread = AutoSearcherThread(query, "optimize")
        self.auto_thread.result_ready.connect(self.on_auto_result)
        self.auto_thread.error_occurred.connect(self.on_search_error)
        self.auto_thread.start()

    def auto_related(self):
        query = self.search_input.text().strip()
        if not query:
            self.result_text.setText(get_text("enter_related_term", self.current_language))
            return
        
        self.result_text.setText(get_text("searching_related", self.current_language))
        self.auto_thread = AutoSearcherThread(query, "related")
        self.auto_thread.result_ready.connect(self.on_auto_result)
        self.auto_thread.error_occurred.connect(self.on_search_error)
        self.auto_thread.start()

    def auto_trending(self):
        query = self.search_input.text().strip()
        if not query:
            self.result_text.setText(get_text("enter_trending_term", self.current_language))
            return
        
        self.result_text.setText("📈 Buscando trending...")
        self.auto_thread = AutoSearcherThread(query, "trending")
        self.auto_thread.result_ready.connect(self.on_auto_result)
        self.auto_thread.error_occurred.connect(self.on_search_error)
        self.auto_thread.start()

    def auto_chrome(self):
        query = self.search_input.text().strip()
        if not query:
            self.result_text.setText(get_text("enter_chrome_term", self.current_language))
            return
        
        self.result_text.setText("🌐 Abriendo Chrome y buscando...")
        self.chrome_thread = ChromeSearchThread(query)
        self.chrome_thread.result_ready.connect(self.on_chrome_result)
        self.chrome_thread.error_occurred.connect(self.on_search_error)
        self.chrome_thread.start()

    def on_auto_result(self, result):
        self.result_text.setText(result)
        self.particles.create_effect(self.width() // 2, self.height() // 2, 40, QColor(100, 200, 255))

    def on_chrome_result(self, result):
        self.result_text.setText(result)
        self.particles.create_effect(self.width() // 2, self.height() // 2, 50, QColor(200, 150, 255))

    def chrome_search(self):
        query = self.chrome_search_input.text().strip()
        if not query:
            return

        self.chrome_result_text.setText("🌐 Abriendo Chrome...")
        self.chrome_thread = ChromeDeepSearchThread(query)
        self.chrome_thread.result_ready.connect(self.on_chrome_tab_result)
        self.chrome_thread.error_occurred.connect(self.on_chrome_error)
        self.chrome_thread.start()

    def chrome_fast_search(self):
        query = self.chrome_search_input.text().strip()
        if not query:
            self.chrome_result_text.setText(get_text("enter_chrome_search", self.current_language))
            return

        self.chrome_result_text.setText("⚡ Abriendo Chrome...")
        self.chrome_thread = ChromeDeepSearchThread(query)
        self.chrome_thread.result_ready.connect(self.on_chrome_tab_result)
        self.chrome_thread.error_occurred.connect(self.on_chrome_error)
        self.chrome_thread.start()

    def check_and_setup_chromedriver(self):
        import os
        current_dir = os.path.dirname(os.path.abspath(__file__))
        driver_path = os.path.join(current_dir, "chromedriver.exe")
        
        if os.path.exists(driver_path):
            return True
        
        chrome_version = get_chrome_version()
        if chrome_version:
            message = get_text("chromedriver_needed", self.current_language).format(version=chrome_version)
        else:
            message = get_text("chromedriver_needed_generic", self.current_language)
        
        reply = QMessageBox.question(
            self,
            "ChromeDriver Faltante",
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            progress_dialog = QMessageBox(
                QMessageBox.Icon.Information,
                get_text("downloading_chromedriver", self.current_language).split("\n")[0],
                get_text("downloading_chromedriver", self.current_language),
                parent=self
            )
            progress_dialog.setStandardButtons(QMessageBox.StandardButton.NoButton)
            progress_dialog.show()
            self.repaint()
            
            success, msg = install_chromedriver()
            progress_dialog.close()
            
            if success:
                QMessageBox.information(
                    self,
                    get_text("installation_complete", self.current_language),
                    get_text("chromedriver_installed", self.current_language).format(msg=msg)
                )
                return True
            else:
                QMessageBox.critical(
                    self,
                    get_text("installation_error", self.current_language),
                    f"❌ {msg}\n\n" + get_text("chromedriver_manual", self.current_language).split("\n\n")[1]
                )
                return False
        else:
            QMessageBox.warning(
                self,
                get_text("chromedriver_manual", self.current_language).split(":")[0],
                get_text("chromedriver_manual", self.current_language)
            )
            return False

    def chrome_deep_search(self):
        query = self.chrome_search_input.text().strip()
        if not query:
            self.chrome_result_text.setText(get_text("enter_chrome_search", self.current_language))
            return
        
        if not self.check_and_setup_chromedriver():
            return

        self.chrome_result_text.setText("🔎 Abriendo Chrome...")
        self.chrome_thread = ChromeDeepSearchThread(query)
        self.chrome_thread.result_ready.connect(self.on_chrome_tab_result)
        self.chrome_thread.error_occurred.connect(self.on_chrome_error)
        self.chrome_thread.start()

    def on_chrome_tab_result(self, result):
        self.chrome_result_text.setText(result)
        self.particles.create_effect(self.width() // 2, self.height() // 2, 45, QColor(150, 200, 255))

    def on_chrome_error(self, error):
        self.chrome_result_text.setText(error)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        self.mouse_pos = event.globalPosition().toPoint()
        
        if self.dragging:
            new_pos = event.globalPosition().toPoint() - self.drag_offset
            self.current_pos = new_pos
            self.move(new_pos)
        
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
        super().mouseReleaseEvent(event)

    def follow_mouse(self):
        pass
    
    def closeEvent(self, event):
        if hasattr(self, 'keyauth_validator'):
            self.keyauth_validator.stop()
            self.keyauth_validator.wait()
        try:
            if self.instagram_thread and self.instagram_thread.isRunning():
                self.instagram_thread.requestInterruption()
                self.instagram_thread.wait(2000)
        except:
            pass
        try:
            if self.twitter_thread and self.twitter_thread.isRunning():
                self.twitter_thread.requestInterruption()
                self.twitter_thread.wait(2000)
        except:
            pass
        try:
            if self.tiktok_thread and self.tiktok_thread.isRunning():
                self.tiktok_thread.requestInterruption()
                self.tiktok_thread.wait(2000)
        except:
            pass
        try:
            if self.threads_thread and self.threads_thread.isRunning():
                self.threads_thread.requestInterruption()
                self.threads_thread.wait(2000)
        except:
            pass
        try:
            if self.invidious_thread and self.invidious_thread.isRunning():
                self.invidious_thread.requestInterruption()
                self.invidious_thread.wait(2000)
        except:
            pass
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_End:
            self.menu_hidden = not self.menu_hidden
            if self.menu_hidden:
                self.showMinimized()
            else:
                self.showNormal()
        else:
            super().keyPressEvent(event)

    def change_language(self):
        lang_code = self.language_combo.currentData()
        if lang_code and lang_code != self.current_language:
            self.current_language = lang_code
            self.recreate_all_tabs()
            self.update_ui_language()

    def recreate_all_tabs(self):
        if not hasattr(self, 'tabs_widget'):
            return
        
        current_index = self.tabs_widget.currentIndex()
        
        while self.tabs_widget.count() > 0:
            self.tabs_widget.removeTab(0)
        
        self.ai_tab_index = self.tabs_widget.addTab(create_ai_tab(self.current_language), get_text("ai_tab", self.current_language))
        self.games_tab_index = self.tabs_widget.addTab(self.create_launcher_tab(), get_text("games_tab", self.current_language))
        self.optimizer_tab_index = self.tabs_widget.addTab(self.create_optimizer_tab(), get_text("system_tab", self.current_language))
        self.discord_tab_index = self.tabs_widget.addTab(create_discord_tab(self.current_language, self.is_pro), get_text("discord_tab", self.current_language))
        self.searcher_tab_index = self.tabs_widget.addTab(self.create_searcher_tab(), get_text("search_tab", self.current_language))
        self.chrome_tab_index = self.tabs_widget.addTab(self.create_chrome_tab(), get_text("chrome_tab", self.current_language))
        self.youtube_tab_index = self.tabs_widget.addTab(self.create_youtube_tab(), get_text("youtube_tab", self.current_language))
        self.music_tab_index = self.tabs_widget.addTab(self.create_music_tab(), get_text("music_tab", self.current_language))
        self.tools_tab_index = self.tabs_widget.addTab(self.create_tools_tab(), get_text("tools_tab", self.current_language))
        self.tracker_tab_index = self.tabs_widget.addTab(self.create_tracker_tab(), get_text("tracker_tab", self.current_language))
        self.contact_tab_index = self.tabs_widget.addTab(self.create_contact_tab(), get_text("contact_tab", self.current_language))
        
        self.tabs_widget.setIconSize(QSize(24, 24))
        self.tabs_widget.setTabIcon(self.youtube_tab_index, QIcon(get_asset_path("youtube.ico")))
        self.tabs_widget.setTabIcon(self.discord_tab_index, QIcon(get_asset_path("discord.ico")))
        self.tabs_widget.setTabIcon(self.chrome_tab_index, QIcon(get_asset_path("chrome.gif")))
        
        self.set_tabs_enabled(self.is_pro)
        
        if 0 <= current_index < self.tabs_widget.count():
            self.tabs_widget.setCurrentIndex(current_index)

    def update_ui_language(self):
        self.readme_btn_ref.setText(get_text("readme_btn", self.current_language))
        self.menu_indicator.setText(get_text("hide_menu", self.current_language))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        from PyQt6.QtCore import QRectF
        rect = QRectF(self.rect())
        
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(15, 20, 25))
        gradient.setColorAt(1, QColor(26, 31, 46))
        
        painter.setBrush(gradient)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect, 14, 14)

    def on_license_expired(self):
        QMessageBox.critical(self, get_text("license_expired_title", self.current_language), get_text("license_expired_message", self.current_language))
        QApplication.instance().quit() # Cierra la aplicación de forma inmediata


def main():
    app = QApplication(sys.argv)
    
    missing_packages = check_and_install_dependencies()
    
    if missing_packages:
        message = get_missing_packages_message(missing_packages)
        reply = QMessageBox.question(
            None,
            "Dependencias Faltantes",
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            progress_dialog = QMessageBox(
                QMessageBox.Icon.Information,
                "Instalando Dependencias",
                "Por favor espera mientras se instalan las dependencias...\n\nEsta ventana se cerrará automáticamente cuando termine.",
                parent=None
            )
            progress_dialog.setStandardButtons(QMessageBox.StandardButton.NoButton)
            progress_dialog.show()
            app.processEvents()
            
            success = install_packages(missing_packages)
            progress_dialog.close()
            
            if success:
                QMessageBox.information(
                    None,
                    "Instalación Completada",
                    "✓ Dependencias instaladas correctamente.\n\nPor favor reinicia la aplicación."
                )
                sys.exit(0)
            else:
                QMessageBox.critical(
                    None,
                    "Error en la Instalación",
                    "❌ No se pudieron instalar las dependencias.\n\nIntenta instalar manualmente:\npip install " + " ".join(missing_packages)
                )
                sys.exit(1)
        else:
            QMessageBox.warning(
                None,
                "Dependencias Requeridas",
                "❌ Las dependencias son necesarias para usar la función Chrome.\n\nPuedes instalarlas más tarde ejecutando:\npip install " + " ".join(missing_packages)
            )
    
    try:
        window = DarkLinkApp()
        window.show()
        sys.exit(app.exec())
    except Exception as e:
        print(f"Error al iniciar la aplicación: {e}")
        QMessageBox.critical(
            None,
            "Error al Iniciar",
            f"❌ Error al iniciar la aplicación:\n{e}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
