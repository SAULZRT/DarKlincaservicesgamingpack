from PyQt6.QtWidgets import QPushButton, QGraphicsDropShadowEffect, QSizePolicy
from PyQt6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QFontMetrics


class CompactDarkLinkButton(QPushButton):
    """Botón galáctico compacto para iconos/emojis pequeños"""
    def __init__(self, text, icon_text=""):
        super().__init__(text)
        self.icon_text = icon_text
        self.base_size = QSize(50, 35)
        self.setMinimumSize(self.base_size)
        self.setMaximumSize(80, 45)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self._hpad_px = 8
        self._vpad_px = 4

        self.shadow = QGraphicsDropShadowEffect()
        self.shadow.setBlurRadius(0)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(0)
        self.setGraphicsEffect(self.shadow)

        self._mode = "dark"
        self.apply_mode_stylesheet()

    def enterEvent(self, event):
        self.shadow.setBlurRadius(8)
        if self._mode == "dark":
            self.shadow.setColor(QColor(120, 140, 255, 170))
        else:
            self.shadow.setColor(QColor(120, 180, 255, 150))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.shadow.setBlurRadius(0)
        super().leaveEvent(event)

    def set_mode(self, mode: str):
        mode = (mode or "").lower()
        if mode not in ("dark", "light"):
            mode = "dark"
        if mode != self._mode:
            self._mode = mode
            self.apply_mode_stylesheet()

    def apply_mode_stylesheet(self):
        if self._mode == "dark":
            self.setStyleSheet("""
                CompactDarkLinkButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #3b2a7a, stop:0.5 #4b3da8, stop:1 #1e88cf);
                    color: #FFD700;
                    border: 1px solid rgba(106, 125, 232, 0.9);
                    border-radius: 8px;
                    padding: 6px 8px;
                    font-weight: 700;
                    font-size: 14px;
                }
                CompactDarkLinkButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #4b3da8, stop:0.5 #1e88cf, stop:1 #23b0ff);
                    border: 1px solid #7aa2ff;
                }
                CompactDarkLinkButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #322268, stop:0.5 #3a76a8, stop:1 #1677b8);
                }
                CompactDarkLinkButton:disabled {
                    background: #394160;
                    color: #9aa5c7;
                    border: 1px solid #4c5580;
                }
            """)
        else:
            self.setStyleSheet("""
                CompactDarkLinkButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #a7d3ff, stop:0.5 #c5b8ff, stop:1 #8fd1ff);
                    color: #FFD700;
                    border: 1px solid rgba(90, 120, 220, 0.9);
                    border-radius: 8px;
                    padding: 6px 8px;
                    font-weight: 700;
                    font-size: 14px;
                }
                CompactDarkLinkButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #c5b8ff, stop:0.5 #8fd1ff, stop:1 #76c6ff);
                    border: 1px solid #6aa3ff;
                }
                CompactDarkLinkButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #98b8ee, stop:0.5 #a7c3ff, stop:1 #8ac0ef);
                }
                CompactDarkLinkButton:disabled {
                    background: #d9e6ff;
                    color: #8896ad;
                    border: 1px solid #b9c8ef;
                }
            """)


class DarkLinkButton(QPushButton):
    def __init__(self, text, icon_text=""):
        super().__init__(text)
        self.icon_text = icon_text
        self.base_size = QSize(160, 45)
        self.setMinimumSize(self.base_size)
        # Permitir expansión horizontal para evitar cortes de texto
        self.setMaximumHeight(55)
        self.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        self.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        # Padding de referencia para el cálculo de ancho
        self._hpad_px = 14
        self._vpad_px = 8

        self.shadow = QGraphicsDropShadowEffect()
        self.shadow.setBlurRadius(0)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(0)
        self.setGraphicsEffect(self.shadow)

        # Modo por defecto: oscuro
        self._mode = "dark"
        self.apply_mode_stylesheet()
        self._update_width_for_text()

    def enterEvent(self, event):
        self.shadow.setBlurRadius(8)
        if self._mode == "dark":
            self.shadow.setColor(QColor(120, 140, 255, 170))
        else:
            self.shadow.setColor(QColor(120, 180, 255, 150))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.shadow.setBlurRadius(0)
        super().leaveEvent(event)

    def set_mode(self, mode: str):
        """
        Cambia el modo de color del botón ('dark' o 'light') y aplica estilos.
        """
        mode = (mode or "").lower()
        if mode not in ("dark", "light"):
            mode = "dark"
        if mode != self._mode:
            self._mode = mode
            self.apply_mode_stylesheet()

    def apply_mode_stylesheet(self):
        """
        Estilo 'galáctico' para ambos modos, con gradientes y brillo sutil.
        """
        if self._mode == "dark":
            self.setStyleSheet("""
                DarkLinkButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #3b2a7a, stop:0.5 #4b3da8, stop:1 #1e88cf);
                    color: #eaf2ff;
                    border: 1px solid rgba(106, 125, 232, 0.9);
                    border-radius: 10px;
                    padding: 8px 14px;
                    font-weight: 700;
                    font-size: 11px;
                    letter-spacing: 0.3px;
                }
                DarkLinkButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #4b3da8, stop:0.5 #1e88cf, stop:1 #23b0ff);
                    border: 1px solid #7aa2ff;
                    padding: 8px 14px;
                }
                DarkLinkButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #322268, stop:0.5 #3a76a8, stop:1 #1677b8);
                    padding: 8px 14px;
                }
                DarkLinkButton:disabled {
                    background: #394160;
                    color: #9aa5c7;
                    border: 1px solid #4c5580;
                }
            """)
        else:
            self.setStyleSheet("""
                DarkLinkButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #a7d3ff, stop:0.5 #c5b8ff, stop:1 #8fd1ff);
                    color: #24324a;
                    border: 1px solid rgba(90, 120, 220, 0.9);
                    border-radius: 10px;
                    padding: 8px 14px;
                    font-weight: 700;
                    font-size: 11px;
                    letter-spacing: 0.3px;
                }
                DarkLinkButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #c5b8ff, stop:0.5 #8fd1ff, stop:1 #76c6ff);
                    border: 1px solid #6aa3ff;
                    padding: 8px 14px;
                }
                DarkLinkButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #98b8ee, stop:0.5 #a7c3ff, stop:1 #8ac0ef);
                    padding: 8px 14px;
                }
                DarkLinkButton:disabled {
                    background: #d9e6ff;
                    color: #8896ad;
                    border: 1px solid #b9c8ef;
                }
            """)
        # Recalcular ancho por si cambia la métrica de fuente/estilo
        self._update_width_for_text()

    def _update_width_for_text(self):
        """
        Ajusta el ancho mínimo para que el texto no se corte.
        """
        fm = QFontMetrics(self.font())
        text = self.text() or ""
        if self.icon_text:
            text = f"{self.icon_text} {text}"
        text_width = fm.horizontalAdvance(text)
        # Añadir padding y un margen extra de seguridad
        required = text_width + (self._hpad_px * 2) + 16
        if required < self.base_size.width():
            required = self.base_size.width()
        self.setMinimumWidth(required)

    def setText(self, text: str) -> None:
        super().setText(text)
        self._update_width_for_text()

    def setMaximumSize(self, *args):
        """
        Evita limitar el ancho máximo para no cortar el texto.
        Respeta únicamente la restricción de altura.
        """
        try:
            if len(args) == 1 and isinstance(args[0], QSize):
                super().setMaximumSize(QSize(16777215, args[0].height()))
            elif len(args) == 2:
                super().setMaximumSize(16777215, int(args[1]))
            else:
                super().setMaximumSize(*args)
        except Exception:
            # Fallback seguro
            super().setMaximumHeight(55)
