DARK_STYLESHEET = """
    QMainWindow, QWidget {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #0a0e27, stop:1 #1a1a3e);
        color: white;
    }
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
            stop:0 #667eea, stop:1 #764ba2);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: bold;
        font-size: 11px;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
            stop:0 #764ba2, stop:1 #667eea);
    }
    QPushButton:pressed {
        padding: 10px 16px;
    }
    QTabBar::tab {
        background: rgba(102, 126, 234, 100);
        color: white;
        padding: 6px 15px;
        border-radius: 4px;
        margin: 3px;
    }
    QTabBar::tab:selected {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #667eea, stop:1 #764ba2);
    }
    QLineEdit, QSpinBox, QComboBox, QTextEdit {
        background: rgba(50, 50, 100, 200);
        color: white;
        border: 1px solid #667eea;
        border-radius: 4px;
        padding: 6px;
    }
    QLineEdit:focus, QTextEdit:focus {
        border: 2px solid #764ba2;
    }
    QListWidget {
        background: rgba(30, 30, 70, 200);
        border: 1px solid #667eea;
        border-radius: 4px;
    }
    QListWidget::item {
        padding: 5px;
        border-radius: 4px;
    }
    QListWidget::item:selected {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #667eea, stop:1 #764ba2);
    }
    QLabel {
        color: white;
    }
    QProgressBar {
        background: rgba(50, 50, 100, 200);
        border: 1px solid #667eea;
        border-radius: 4px;
        text-align: center;
    }
    QProgressBar::chunk {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #667eea, stop:1 #764ba2);
        border-radius: 4px;
    }
    QCheckBox {
        color: white;
    }
    QScrollBar:vertical {
        background: rgba(30, 30, 70, 200);
        width: 12px;
        border-radius: 6px;
    }
    QScrollBar::handle:vertical {
        background: #667eea;
        border-radius: 6px;
    }
"""

TITLE_STYLE = "color: #ffffff; font-weight: bold; font-family: Segoe UI;"

STATS_STYLE = "color: #00ff88; font-family: Courier;"

RESULT_STYLE = "color: #00ff88; font-family: Courier; padding: 10px;"

DARK_STYLESHEET_DARKLINK = """
    QMainWindow {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #0f1419, stop:1 #1a1f2e);
        color: white;
        border-radius: 12px;
    }
    QWidget {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #0f1419, stop:1 #1a1f2e);
        color: white;
    }
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #5a67d8, stop:1 #4c51bf);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 6px 14px;
        font-weight: bold;
        font-size: 10px;
        font-family: Segoe UI;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #6d76e9, stop:1 #5a67d8);
    }
    QPushButton:pressed {
        padding: 7px 14px 5px 14px;
    }
    QTabBar::tab {
        background: rgba(60, 70, 150, 80);
        color: #b8c5f0;
        padding: 8px 20px;
        border-radius: 4px;
        margin: 3px 2px;
        font-size: 10px;
        font-family: Segoe UI;
        border: none;
    }
    QTabBar::tab:hover {
        background: rgba(60, 70, 150, 120);
    }
    QTabBar::tab:selected {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #5a67d8, stop:1 #4c51bf);
        color: white;
        border-bottom: 3px solid #6d76e9;
    }
    QLineEdit {
        background: rgba(30, 35, 60, 200);
        color: white;
        border: 1px solid rgba(106, 125, 232, 0.5);
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 10px;
        font-family: Segoe UI;
        selection-background-color: #5a67d8;
    }
    QLineEdit:focus {
        border: 2px solid #6d76e9;
        background: rgba(30, 35, 60, 240);
    }
    QListWidget {
        background: rgba(25, 30, 55, 200);
        border: 1px solid rgba(106, 125, 232, 0.4);
        border-radius: 5px;
    }
    QListWidget::item {
        padding: 6px;
        border-radius: 3px;
        margin: 1px;
    }
    QListWidget::item:hover {
        background: rgba(106, 125, 232, 0.2);
    }
    QListWidget::item:selected {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #5a67d8, stop:1 #4c51bf);
        border-radius: 3px;
    }
    QLabel {
        color: white;
        font-family: Segoe UI;
    }
    QProgressBar {
        background: rgba(30, 35, 60, 200);
        border: 1px solid rgba(106, 125, 232, 0.4);
        border-radius: 4px;
        text-align: center;
        padding: 1px;
    }
    QProgressBar::chunk {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #5a67d8, stop:1 #4c51bf);
        border-radius: 3px;
    }
    QTextEdit {
        background: rgba(25, 30, 55, 220);
        color: #00ff88;
        border: 1px solid rgba(106, 125, 232, 0.4);
        border-radius: 5px;
        font-family: Consolas, Monaco;
        font-size: 9px;
        padding: 6px;
    }
    QTextEdit:focus {
        border: 2px solid #6d76e9;
    }
    QScrollBar:vertical {
        background: rgba(25, 30, 55, 150);
        width: 10px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical {
        background: rgba(106, 125, 232, 0.6);
        border-radius: 5px;
        min-height: 20px;
    }
    QScrollBar::handle:vertical:hover {
        background: rgba(106, 125, 232, 0.8);
    }
    QCheckBox {
        color: white;
        font-family: Segoe UI;
        spacing: 5px;
    }
    QCheckBox::indicator {
        border: 1px solid rgba(106, 125, 232, 0.5);
        border-radius: 3px;
        width: 14px;
        height: 14px;
    }
    QCheckBox::indicator:checked {
        background: #5a67d8;
    }
"""

LIGHT_STYLESHEET_DARKLINK = """
    QMainWindow {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #f6fbff, stop:1 #e9f0ff);
        color: #1f2a44;
        border-radius: 12px;
    }
    QWidget {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #f6fbff, stop:1 #e9f0ff);
        color: #1f2a44;
    }
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #8fb6ff, stop:1 #7aa0ff);
        color: #1f2a44;
        border: none;
        border-radius: 6px;
        padding: 6px 14px;
        font-weight: bold;
        font-size: 10px;
        font-family: Segoe UI;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #9dc1ff, stop:1 #8fb6ff);
    }
    QPushButton:pressed {
        padding: 7px 14px 5px 14px;
    }
    QTabBar::tab {
        background: rgba(110, 140, 245, 80);
        color: #314a7a;
        padding: 8px 20px;
        border-radius: 4px;
        margin: 3px 2px;
        font-size: 10px;
        font-family: Segoe UI;
        border: none;
    }
    QTabBar::tab:hover {
        background: rgba(110, 140, 245, 120);
    }
    QTabBar::tab:selected {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #8fb6ff, stop:1 #7aa0ff);
        color: #122039;
        border-bottom: 3px solid #9dc1ff;
    }
    QLineEdit {
        background: #ffffff;
        color: #1f2a44;
        border: 1px solid rgba(110, 140, 245, 0.6);
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 10px;
        font-family: Segoe UI;
        selection-background-color: #8fb6ff;
    }
    QLineEdit:focus {
        border: 2px solid #9dc1ff;
        background: #ffffff;
    }
    QListWidget {
        background: #ffffff;
        border: 1px solid rgba(110, 140, 245, 0.4);
        border-radius: 5px;
    }
    QListWidget::item {
        padding: 6px;
        border-radius: 3px;
        margin: 1px;
    }
    QListWidget::item:hover {
        background: rgba(110, 140, 245, 0.15);
    }
    QListWidget::item:selected {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #8fb6ff, stop:1 #7aa0ff);
        color: #122039;
        border-radius: 3px;
    }
    QLabel {
        color: #1f2a44;
        font-family: Segoe UI;
    }
    QProgressBar {
        background: #ffffff;
        border: 1px solid rgba(110, 140, 245, 0.4);
        border-radius: 4px;
        text-align: center;
        padding: 1px;
        color: #1f2a44;
    }
    QProgressBar::chunk {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #8fb6ff, stop:1 #7aa0ff);
        border-radius: 3px;
    }
    QTextEdit {
        background: #ffffff;
        color: #1f2a44;
        border: 1px solid rgba(110, 140, 245, 0.4);
        border-radius: 5px;
        font-family: Consolas, Monaco;
        font-size: 9px;
        padding: 6px;
    }
    QTextEdit:focus {
        border: 2px solid #9dc1ff;
    }
    QScrollBar:vertical {
        background: rgba(220, 230, 255, 0.5);
        width: 10px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical {
        background: rgba(110, 140, 245, 0.6);
        border-radius: 5px;
        min-height: 20px;
    }
    QScrollBar::handle:vertical:hover {
        background: rgba(110, 140, 245, 0.8);
    }
    QCheckBox {
        color: #1f2a44;
        font-family: Segoe UI;
        spacing: 5px;
    }
    QCheckBox::indicator {
        border: 1px solid rgba(110, 140, 245, 0.6);
        border-radius: 3px;
        width: 14px;
        height: 14px;
        background: #ffffff;
    }
    QCheckBox::indicator:checked {
        background: #7aa0ff;
        border: 1px solid #7aa0ff;
    }
"""