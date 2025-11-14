from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QProgressBar, QTextEdit
)
from PyQt6.QtCore import Qt, QTimer, QRect
from PyQt6.QtGui import QPainter, QLinearGradient, QColor
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
import os

class VideoPlayerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        # Timer para la animación de ondas
        self.wave_timer = QTimer()
        self.wave_timer.setInterval(50)  # Actualizar cada 50ms para más suavidad
        self.wave_timer.timeout.connect(self.update_animations)
        self.wave_heights = [0] * 10  # 10 barras de onda
        self.wave_direction = [1] * 10  # Dirección de animación para cada barra

        # Atributos para la sincronización de letras
        self.total_lyrics_lines = 0
        self.current_lyrics_line = 0

        # Etiqueta para mostrar el nombre de la pista
        self.track_label = QLabel()
        self.track_label.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 10px;
            padding: 4px;
        """)
        self.track_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Botones de control
        self.play_btn = QPushButton('▶️')
        self.pause_btn = QPushButton('⏸️')
        self.stop_btn = QPushButton('⏹️')
        self.next_btn = QPushButton('⏭️')

        # Conectar botones
        self.play_btn.clicked.connect(self.play_media)
        self.pause_btn.clicked.connect(self.pause_media)
        self.stop_btn.clicked.connect(self.stop_media)
        self.next_btn.clicked.connect(self.skip_to_next)
        
        # Variable para controlar el estado
        self.was_playing = False
        self.automusic_enabled = False
        self.next_track_callback = None

        # Control de volumen
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(50)  # 50% por defecto
        self.volume_slider.setMaximumWidth(100)
        self.volume_slider.valueChanged.connect(self.on_volume_changed)
        self.audio_output.setVolume(0.5)  # 50% inicial

        # Barra de progreso (ahora un slider interactivo)
        self.position_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0) # Se establecerá el rango al cargar la duración de la media
        self.position_slider.setMaximumHeight(8)
        self.position_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #999999;
                height: 8px;
                background: rgba(30, 35, 45, 180);
                margin: 2px 0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: rgba(106, 125, 232, 0.9);
                border: 1px solid #5C5C5C;
                width: 12px;
                margin: -2px 0px; 
                border-radius: 6px;
            }
            QSlider::add-page:horizontal { background: rgba(106, 125, 232, 0.8); }
            QSlider::sub-page:horizontal { background: rgba(30, 35, 45, 180); }
        """)
        self.position_slider.sliderMoved.connect(self.on_slider_moved)

        # Widget para mostrar las letras
        # self.lyrics_display = QTextEdit()
        # self.lyrics_display.setReadOnly(True) # Las letras no deben ser editables
        # self.lyrics_display.setStyleSheet("""
        #     QTextEdit {
        #         background-color: rgba(20, 25, 35, 150);
        #         border: 1px solid rgba(106, 125, 232, 0.3);
        #         border-radius: 6px;
        #         color: #e0e0e0; /* Color de texto claro */
        #         font-family: Consolas, 'Segoe UI';
        #         font-size: 10px;
        #         padding: 10px;
        #     }
        # """)
        # self.lyrics_display.setMinimumHeight(100)

        # Conectar eventos del reproductor
        self.player.durationChanged.connect(self.on_duration_changed)
        self.player.positionChanged.connect(self.on_position_changed)
        self.player.mediaStatusChanged.connect(self.on_media_status_changed)
        self.player.playbackStateChanged.connect(self.on_playback_state_changed)

        # Layout de controles
        controls_layout = QHBoxLayout()
        controls_layout.addWidget(self.play_btn)
        controls_layout.addWidget(self.pause_btn)
        controls_layout.addWidget(self.stop_btn)
        controls_layout.addWidget(self.next_btn)
        controls_layout.addWidget(self.volume_slider)
        controls_layout.addStretch()

        # Layout principal
        # Contenedor de ondas
        wave_container = QWidget()
        wave_container.setFixedHeight(40)
        wave_container.setStyleSheet("""
            background: rgba(20, 25, 35, 180);
            border: 1px solid rgba(106, 125, 232, 0.3);
            border-radius: 6px;
        """)
        wave_layout = QHBoxLayout(wave_container)
        wave_layout.setContentsMargins(10, 0, 10, 0)

        self.title_label = QLabel("🎵 DarKlinca Music")
        self.title_label.setStyleSheet("""
            color: #00ff88;
            font-weight: bold;
            font-family: Segoe UI;
            font-size: 12px;
        """)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Widget personalizado para las ondas
        self.wave_widget = QWidget()
        self.wave_widget.setFixedSize(200, 30)
        self.wave_widget.paintEvent = self.paint_waves
        
        wave_layout.addWidget(self.title_label)
        wave_layout.addWidget(self.wave_widget)

        # Layout principal
        layout = QVBoxLayout()
        layout.addWidget(wave_container)
        layout.addWidget(self.track_label)
        layout.addWidget(self.position_slider) # Usar el nuevo slider de posición
        # layout.addWidget(self.lyrics_display) # Añadir el widget de letras
        layout.addLayout(controls_layout)

        # Mensaje informativo sobre versión PRO
        # info_label = QLabel("💎 Recuerda que estas opciones son de pago")
        # info_label.setStyleSheet("""
        #     color: #667eea;
        #     font-family: Segoe UI;
        #     font-size: 11px;
        #     padding: 8px;
        #     margin: 4px;
        #     border: 1px solid rgba(102, 126, 234, 0.3);
        #     border-radius: 4px;
        #     background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(102, 126, 234, 0.1), stop:1 rgba(118, 75, 162, 0.1));
        # """)
        # info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # layout.addWidget(info_label)

        self.setLayout(layout)

    def set_source(self, file_path):
        from PyQt6.QtCore import QUrl
        url = QUrl.fromLocalFile(file_path)
        self.player.setSource(url)
        filename = os.path.basename(file_path)
        self.track_label.setText(filename)

        # # Cargar letras si existen
        # lyrics_file_path = os.path.splitext(file_path)[0] + ".txt"
        # if os.path.exists(lyrics_file_path):
        #     try:
        #         with open(lyrics_file_path, "r", encoding="utf-8") as f:
        #             lyrics_content = f.read()
        #         self.lyrics_display.setText(lyrics_content)
        #         self.total_lyrics_lines = lyrics_content.count('\n') + 1 # Contar líneas
        #         self.current_lyrics_line = 0 # Reiniciar línea actual
        #         # Assuming progress_updated is a signal or attribute you might add later
        #         # self.progress_updated.emit(f"Letras cargadas para {filename}") 
        #     except Exception as e:
        #         self.lyrics_display.setText("Error al cargar las letras.")
        #         # Assuming progress_updated is a signal or attribute you might add later
        #         # self.progress_updated.emit(f"Error al cargar letras para {filename}: {e}")
        # else:
        #     self.lyrics_display.setText("No hay letras disponibles.")
        #     # Assuming progress_updated is a signal or attribute you might add later
        #     # self.progress_updated.emit(f"No se encontraron letras para {filename}")

    def play_media(self):
        self.player.play()
        
    def pause_media(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.was_playing = True
        else:
            if self.was_playing:
                self.player.play()
                self.was_playing = False
                
    def stop_media(self):
        self.player.stop()
        self.player.setPosition(0)
        self.was_playing = False

    def skip_to_next(self):
        if self.next_track_callback:
            self.next_track_callback()

    def on_volume_changed(self, value):
        self.audio_output.setVolume(value / 100.0)

    def on_duration_changed(self, duration):
        self.position_slider.setRange(0, duration)

    def on_position_changed(self, position):
        # Solo actualiza el slider si no está siendo arrastrado por el usuario
        if not self.position_slider.isSliderDown():
            self.position_slider.setValue(position)

        # Sincronización básica de letras
        if self.total_lyrics_lines > 0 and self.player.duration() > 0:
            # Calcular el progreso de la canción como un porcentaje
            progress_percent = position / self.player.duration()
            
            # Calcular la línea de letras a mostrar (aproximado)
            target_line = int(self.total_lyrics_lines * progress_percent)
            
            # Desplazar el scroll del QTextEdit
            # Asegurarse de que no exceda el número de bloques de texto (líneas visibles)
            text_cursor = self.lyrics_display.textCursor()
            current_block = text_cursor.blockNumber()
            
            if target_line != self.current_lyrics_line:
                self.current_lyrics_line = target_line
                
                # Mover el cursor al bloque objetivo para que el scroll se centre
                new_block_number = min(target_line, self.lyrics_display.document().blockCount() - 1)
                new_cursor = self.lyrics_display.textCursor()
                new_cursor.setPosition(self.lyrics_display.document().findBlockByNumber(new_block_number).position())
                self.lyrics_display.setTextCursor(new_cursor)

    def on_slider_moved(self, position):
        self.player.setPosition(position)

    def on_media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self.automusic_enabled and self.next_track_callback:
                self.next_track_callback()
            else:
                self.player.setPosition(0)
                self.player.stop()
            
    def on_playback_state_changed(self, state):
        pass  # Simple handler for state changes

    def paint_waves(self, event):
        painter = QPainter(self.wave_widget)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Gradient de fondo
        gradient = QLinearGradient(0, 0, 0, self.wave_widget.height())
        gradient.setColorAt(0, QColor(20, 25, 35, 180))
        gradient.setColorAt(1, QColor(10, 15, 25, 180))
        painter.fillRect(self.wave_widget.rect(), gradient)

        # Dibujar barras de onda
        for i, height in enumerate(self.wave_heights):
            x = int(i * (self.wave_widget.width() / len(self.wave_heights)))
            y = int(self.wave_widget.height() - height)
            width = int((self.wave_widget.width() / len(self.wave_heights)) - 2)
            painter.setBrush(QColor(106, 125, 232, 220))
            painter.drawRect(x, y, width, int(height))

    def update_animations(self):
        import random # Importar random para añadir aleatoriedad

        if not hasattr(self, 'wave_heights') or not hasattr(self, 'wave_direction'):
            return
        volume = self.audio_output.volume() if hasattr(self, 'audio_output') else 0.5
        max_height_base = 15 # Altura base máxima de las ondas
        volume_factor = volume * 20 # Ajustar la influencia del volumen

        for i in range(len(self.wave_heights)):
            # Altura máxima dinámica basada en el volumen
            max_current_height = max_height_base + volume_factor + random.randint(-5, 5)
            if max_current_height < 5: max_current_height = 5 # Asegurar una altura mínima

            # Velocidad de cambio con aleatoriedad
            change_speed = 1 + (volume * 4) + random.uniform(-0.5, 0.5) # Velocidad base + volumen + aleatoriedad

            if self.wave_direction[i] == 1:
                self.wave_heights[i] += change_speed
                if self.wave_heights[i] >= max_current_height:
                    self.wave_heights[i] = max_current_height # Clamp para evitar que se pase
                    self.wave_direction[i] = -1
            else:
                self.wave_heights[i] -= change_speed
                if self.wave_heights[i] <= 0:
                    self.wave_heights[i] = 0 # Clamp para evitar que sea negativo
                    self.wave_direction[i] = 1
        if hasattr(self, 'wave_widget'):
            self.wave_widget.update()