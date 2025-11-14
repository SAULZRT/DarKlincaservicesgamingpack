# -*- coding: utf-8 -*-
"""
Creador de Embeds de Discord
Permite crear embeds personalizados y enviarlos a webhooks
"""

import requests
import json
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QScrollArea, QFrame, QColorDialog,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QSpinBox, QCheckBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor


def create_discord_tab(current_language="es", is_pro=False):
    """Crea la pestaña de Discord Embed Creator"""
    from translations import get_text
    
    widget = QWidget()
    main_layout = QVBoxLayout()
    main_layout.setContentsMargins(10, 10, 10, 10)
    main_layout.setSpacing(10)
    
    # Título
    title = QLabel("💬 Creador de Embeds de Discord")
    title.setStyleSheet("""
        color: #00ff88;
        font-weight: bold;
        font-size: 16px;
        padding: 8px;
    """)
    main_layout.addWidget(title)
    
    # Mensaje PRO si no está activado
    if not is_pro:
        pro_label = QLabel(get_text("advanced_tools", current_language))
        pro_label.setStyleSheet("""
            color: #ff6464;
            font-weight: bold;
            font-size: 12px;
            padding: 10px;
            background-color: rgba(255, 100, 100, 0.1);
            border: 1px solid rgba(255, 100, 100, 0.3);
            border-radius: 4px;
        """)
        pro_label.setWordWrap(True)
        main_layout.addWidget(pro_label)
    
    # Scroll area
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setStyleSheet("""
        QScrollArea {
            border: 2px solid rgba(106, 125, 232, 0.5);
            border-radius: 6px;
            background-color: rgba(20, 25, 35, 150);
        }
    """)
    
    content_widget = QWidget()
    content_layout = QVBoxLayout()
    content_layout.setSpacing(15)
    content_layout.setContentsMargins(10, 10, 10, 10)
    
    # Sección: Webhook URL
    webhook_frame = QFrame()
    webhook_frame.setFrameShape(QFrame.Shape.Box)
    webhook_frame.setStyleSheet("""
        QFrame {
            border: 1px solid rgba(106, 125, 232, 0.4);
            border-radius: 4px;
            background-color: rgba(15, 20, 30, 180);
            padding: 8px;
        }
    """)
    webhook_layout = QVBoxLayout()
    webhook_label = QLabel("🔗 Webhook URL (Obligatorio)")
    webhook_label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px;")
    webhook_help = QLabel("Copia la URL del webhook desde Discord: Configuración del Canal → Integraciones → Webhooks")
    webhook_help.setStyleSheet("color: #888888; font-size: 9px; font-style: italic;")
    webhook_help.setWordWrap(True)
    webhook_input = QLineEdit()
    webhook_input.setPlaceholderText("https://discord.com/api/webhooks/123456789/abcdefghijklmnop...")
    webhook_input.setStyleSheet("""
        QLineEdit {
            background-color: rgba(30, 30, 60, 200);
            border: 1px solid rgba(106, 125, 232, 0.3);
            border-radius: 4px;
            color: #ffffff;
            padding: 8px;
            font-size: 10px;
        }
        QLineEdit:focus {
            border: 1px solid rgba(0, 255, 136, 0.6);
        }
    """)
    webhook_layout.addWidget(webhook_label)
    webhook_layout.addWidget(webhook_help)
    webhook_layout.addWidget(webhook_input)
    webhook_frame.setLayout(webhook_layout)
    content_layout.addWidget(webhook_frame)
    
    # Sección: Información Básica del Embed
    basic_frame = QFrame()
    basic_frame.setFrameShape(QFrame.Shape.Box)
    basic_frame.setStyleSheet("""
        QFrame {
            border: 1px solid rgba(106, 125, 232, 0.4);
            border-radius: 4px;
            background-color: rgba(15, 20, 30, 180);
            padding: 8px;
        }
    """)
    basic_layout = QVBoxLayout()
    basic_title = QLabel("📝 Información Básica")
    basic_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
    basic_layout.addWidget(basic_title)
    
    # Título
    title_label = QLabel("📌 Título:")
    title_label.setStyleSheet("color: #ffffff; font-size: 10px; font-weight: bold;")
    title_input = QLineEdit()
    title_input.setPlaceholderText("Ejemplo: ¡Nuevo Evento!")
    title_input.setStyleSheet(webhook_input.styleSheet())
    title_input.setToolTip("El título principal del embed (aparece en la parte superior)")
    
    # Descripción
    desc_label = QLabel("📝 Descripción:")
    desc_label.setStyleSheet("color: #ffffff; font-size: 10px; font-weight: bold;")
    desc_input = QTextEdit()
    desc_input.setPlaceholderText("Ejemplo: Este es un evento importante que no te puedes perder...")
    desc_input.setMaximumHeight(120)
    desc_input.setStyleSheet("""
        QTextEdit {
            background-color: rgba(30, 30, 60, 200);
            border: 1px solid rgba(106, 125, 232, 0.3);
            border-radius: 4px;
            color: #ffffff;
            padding: 8px;
            font-size: 10px;
        }
        QTextEdit:focus {
            border: 1px solid rgba(0, 255, 136, 0.6);
        }
    """)
    desc_input.setToolTip("La descripción principal del embed (texto largo permitido)")
    
    # Color
    color_layout = QHBoxLayout()
    color_label = QLabel("🎨 Color de la Barra Lateral:")
    color_label.setStyleSheet("color: #ffffff; font-size: 10px; font-weight: bold;")
    color_display = QLabel()
    color_display.setMinimumSize(60, 35)
    color_display.setMaximumSize(60, 35)
    color_display.setStyleSheet("""
        QLabel {
            background-color: #5865F2;
            border: 2px solid rgba(106, 125, 232, 0.6);
            border-radius: 4px;
        }
    """)
    color_btn = QPushButton("🎨 Cambiar Color")
    color_btn.setStyleSheet("""
        QPushButton {
            background-color: rgba(106, 125, 232, 0.3);
            color: #ffffff;
            border: 1px solid rgba(106, 125, 232, 0.5);
            border-radius: 4px;
            padding: 8px 12px;
            font-size: 10px;
        }
        QPushButton:hover {
            background-color: rgba(106, 125, 232, 0.5);
        }
    """)
    color_btn.setToolTip("Selecciona el color de la barra lateral del embed")
    selected_color = [0x5865F2]  # Color por defecto (Discord blue)
    
    def choose_color():
        color = QColorDialog.getColor(QColor(selected_color[0]), widget, "Seleccionar Color")
        if color.isValid():
            selected_color[0] = color.rgb() & 0xFFFFFF  # Solo RGB, sin alpha
            color_display.setStyleSheet(f"""
                QLabel {{
                    background-color: #{selected_color[0]:06X};
                    border: 1px solid rgba(106, 125, 232, 0.5);
                    border-radius: 4px;
                }}
            """)
    
    color_btn.clicked.connect(choose_color)
    color_layout.addWidget(color_label)
    color_layout.addWidget(color_display)
    color_layout.addWidget(color_btn)
    color_layout.addStretch()
    
    # URL del título
    title_url_label = QLabel("🔗 URL del Título (opcional):")
    title_url_label.setStyleSheet("color: #ffffff; font-size: 10px; font-weight: bold;")
    title_url_input = QLineEdit()
    title_url_input.setPlaceholderText("https://ejemplo.com (hace el título clickeable)")
    title_url_input.setStyleSheet(webhook_input.styleSheet())
    title_url_input.setToolTip("Si agregas una URL, el título será un enlace clickeable")
    
    basic_layout.addWidget(title_label)
    basic_layout.addWidget(title_input)
    basic_layout.addWidget(desc_label)
    basic_layout.addWidget(desc_input)
    basic_layout.addLayout(color_layout)
    basic_layout.addWidget(title_url_label)
    basic_layout.addWidget(title_url_input)
    basic_frame.setLayout(basic_layout)
    content_layout.addWidget(basic_frame)
    
    # Sección: Autor
    author_frame = QFrame()
    author_frame.setFrameShape(QFrame.Shape.Box)
    author_frame.setStyleSheet(basic_frame.styleSheet())
    author_layout = QVBoxLayout()
    author_title = QLabel("👤 Autor")
    author_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
    
    author_name_label = QLabel("Nombre:")
    author_name_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    author_name_input = QLineEdit()
    author_name_input.setPlaceholderText("Nombre del autor...")
    author_name_input.setStyleSheet(webhook_input.styleSheet())
    
    author_url_label = QLabel("URL (opcional):")
    author_url_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    author_url_input = QLineEdit()
    author_url_input.setPlaceholderText("https://...")
    author_url_input.setStyleSheet(webhook_input.styleSheet())
    
    author_icon_label = QLabel("Icono URL (opcional):")
    author_icon_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    author_icon_input = QLineEdit()
    author_icon_input.setPlaceholderText("https://...")
    author_icon_input.setStyleSheet(webhook_input.styleSheet())
    
    author_layout.addWidget(author_title)
    author_layout.addWidget(author_name_label)
    author_layout.addWidget(author_name_input)
    author_layout.addWidget(author_url_label)
    author_layout.addWidget(author_url_input)
    author_layout.addWidget(author_icon_label)
    author_layout.addWidget(author_icon_input)
    author_frame.setLayout(author_layout)
    content_layout.addWidget(author_frame)
    
    # Sección: Imágenes
    image_frame = QFrame()
    image_frame.setFrameShape(QFrame.Shape.Box)
    image_frame.setStyleSheet(basic_frame.styleSheet())
    image_layout = QVBoxLayout()
    image_title = QLabel("🖼️ Imágenes")
    image_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
    
    thumbnail_label = QLabel("Miniatura URL:")
    thumbnail_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    thumbnail_input = QLineEdit()
    thumbnail_input.setPlaceholderText("https://...")
    thumbnail_input.setStyleSheet(webhook_input.styleSheet())
    
    image_label = QLabel("Imagen URL:")
    image_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    image_input = QLineEdit()
    image_input.setPlaceholderText("https://...")
    image_input.setStyleSheet(webhook_input.styleSheet())
    
    image_layout.addWidget(image_title)
    image_layout.addWidget(thumbnail_label)
    image_layout.addWidget(thumbnail_input)
    image_layout.addWidget(image_label)
    image_layout.addWidget(image_input)
    image_frame.setLayout(image_layout)
    content_layout.addWidget(image_frame)
    
    # Sección: Footer
    footer_frame = QFrame()
    footer_frame.setFrameShape(QFrame.Shape.Box)
    footer_frame.setStyleSheet(basic_frame.styleSheet())
    footer_layout = QVBoxLayout()
    footer_title = QLabel("📌 Footer")
    footer_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
    
    footer_text_label = QLabel("Texto:")
    footer_text_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    footer_text_input = QLineEdit()
    footer_text_input.setPlaceholderText("Texto del footer...")
    footer_text_input.setStyleSheet(webhook_input.styleSheet())
    
    footer_icon_label = QLabel("Icono URL (opcional):")
    footer_icon_label.setStyleSheet("color: #ffffff; font-size: 10px;")
    footer_icon_input = QLineEdit()
    footer_icon_input.setPlaceholderText("https://...")
    footer_icon_input.setStyleSheet(webhook_input.styleSheet())
    
    timestamp_check = QCheckBox("Incluir Timestamp (fecha/hora actual)")
    timestamp_check.setStyleSheet("color: #ffffff; font-size: 10px;")
    
    footer_layout.addWidget(footer_title)
    footer_layout.addWidget(footer_text_label)
    footer_layout.addWidget(footer_text_input)
    footer_layout.addWidget(footer_icon_label)
    footer_layout.addWidget(footer_icon_input)
    footer_layout.addWidget(timestamp_check)
    footer_frame.setLayout(footer_layout)
    content_layout.addWidget(footer_frame)
    
    # Sección: Campos (Fields) - Mejorada con scroll
    fields_frame = QFrame()
    fields_frame.setFrameShape(QFrame.Shape.Box)
    fields_frame.setStyleSheet(basic_frame.styleSheet())
    fields_layout = QVBoxLayout()
    fields_title = QLabel("📋 Campos (Fields)")
    fields_title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 12px; padding: 4px;")
    fields_help = QLabel("Agrega campos personalizados con información adicional. Cada campo tiene un nombre y un valor. Marca 'Inline' para que aparezcan en la misma fila.")
    fields_help.setStyleSheet("color: #888888; font-size: 9px; font-style: italic; padding: 2px;")
    fields_help.setWordWrap(True)
    
    # Contenedor con scroll para la tabla
    fields_scroll = QScrollArea()
    fields_scroll.setWidgetResizable(True)
    fields_scroll.setMinimumHeight(350)
    fields_scroll.setMaximumHeight(450)
    fields_scroll.setStyleSheet("""
        QScrollArea {
            border: 1px solid rgba(106, 125, 232, 0.3);
            border-radius: 4px;
            background-color: rgba(20, 25, 35, 200);
        }
        QScrollBar:vertical {
            background-color: rgba(106, 125, 232, 0.2);
            width: 12px;
            border-radius: 6px;
        }
        QScrollBar::handle:vertical {
            background-color: rgba(106, 125, 232, 0.6);
            border-radius: 6px;
            min-height: 20px;
        }
        QScrollBar::handle:vertical:hover {
            background-color: rgba(106, 125, 232, 0.8);
        }
    """)
    
    fields_table = QTableWidget()
    fields_table.setColumnCount(3)
    fields_table.setHorizontalHeaderLabels(["Nombre", "Valor", "Inline"])
    fields_table.horizontalHeader().setStyleSheet("""
        QHeaderView::section {
            background-color: rgba(106, 125, 232, 0.3);
            color: #00ff88;
            font-weight: bold;
            padding: 6px;
            border: none;
            font-size: 11px;
        }
    """)
    fields_table.setStyleSheet("""
        QTableWidget {
            background-color: rgba(20, 25, 35, 200);
            color: #ffffff;
            border: none;
            gridline-color: rgba(106, 125, 232, 0.2);
            font-size: 10px;
        }
        QTableWidget::item {
            padding: 8px;
            min-height: 30px;
        }
        QTableWidget::item:selected {
            background-color: rgba(0, 255, 136, 0.3);
        }
    """)
    fields_table.horizontalHeader().setStretchLastSection(False)
    fields_table.setColumnWidth(0, 200)  # Nombre
    fields_table.setColumnWidth(1, 400)  # Valor (más ancho)
    fields_table.setColumnWidth(2, 80)   # Inline
    fields_table.setAlternatingRowColors(True)
    fields_table.verticalHeader().setVisible(False)
    
    # Hacer que la tabla sea editable y tenga mejor altura de filas
    fields_table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.SelectedClicked)
    
    fields_scroll.setWidget(fields_table)
    
    fields_btn_layout = QHBoxLayout()
    add_field_btn = QPushButton("➕ Agregar Campo")
    add_field_btn.setStyleSheet("""
        QPushButton {
            background-color: rgba(0, 255, 136, 0.3);
            color: #00ff88;
            border: 1px solid rgba(0, 255, 136, 0.5);
            border-radius: 4px;
            padding: 6px;
        }
        QPushButton:hover {
            background-color: rgba(0, 255, 136, 0.5);
        }
    """)
    
    remove_field_btn = QPushButton("➖ Eliminar Campo")
    remove_field_btn.setStyleSheet("""
        QPushButton {
            background-color: rgba(255, 100, 100, 0.3);
            color: #ff6464;
            border: 1px solid rgba(255, 100, 100, 0.5);
            border-radius: 4px;
            padding: 6px;
        }
        QPushButton:hover {
            background-color: rgba(255, 100, 100, 0.5);
        }
    """)
    
    def add_field():
        row = fields_table.rowCount()
        fields_table.insertRow(row)
        name_item = QTableWidgetItem("")
        value_item = QTableWidgetItem("")
        # Hacer que las celdas sean editables
        name_item.setFlags(name_item.flags() | Qt.ItemFlag.ItemIsEditable)
        value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
        fields_table.setItem(row, 0, name_item)
        fields_table.setItem(row, 1, value_item)
        checkbox = QCheckBox()
        checkbox.setChecked(False)
        checkbox.setStyleSheet("""
            QCheckBox {
                color: #ffffff;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            QCheckBox::indicator:checked {
                background-color: #00ff88;
            }
        """)
        fields_table.setCellWidget(row, 2, checkbox)
        # Seleccionar la nueva fila
        fields_table.selectRow(row)
        fields_table.setCurrentCell(row, 0)
    
    def remove_field():
        current_row = fields_table.currentRow()
        if current_row >= 0:
            fields_table.removeRow(current_row)
    
    add_field_btn.clicked.connect(add_field)
    remove_field_btn.clicked.connect(remove_field)
    
    fields_btn_layout.addWidget(add_field_btn)
    fields_btn_layout.addWidget(remove_field_btn)
    fields_btn_layout.addStretch()
    
    fields_layout.addWidget(fields_title)
    fields_layout.addWidget(fields_help)
    fields_layout.addWidget(fields_scroll)
    fields_layout.addLayout(fields_btn_layout)
    fields_frame.setLayout(fields_layout)
    content_layout.addWidget(fields_frame)
    
    # Botones de acción
    action_layout = QHBoxLayout()
    
    send_btn = QPushButton("📤 Enviar Embed")
    send_btn.setStyleSheet("""
        QPushButton {
            background-color: #5865F2;
            color: #ffffff;
            font-weight: bold;
            border: none;
            border-radius: 4px;
            padding: 10px 20px;
            font-size: 12px;
        }
        QPushButton:hover {
            background-color: #4752C4;
        }
    """)
    
    preview_btn = QPushButton("👁️ Vista Previa JSON")
    preview_btn.setStyleSheet("""
        QPushButton {
            background-color: rgba(106, 125, 232, 0.3);
            color: #ffffff;
            border: 1px solid rgba(106, 125, 232, 0.5);
            border-radius: 4px;
            padding: 10px 20px;
            font-size: 12px;
        }
        QPushButton:hover {
            background-color: rgba(106, 125, 232, 0.5);
        }
    """)
    
    def build_embed():
        """Construye el objeto embed"""
        embed = {}
        
        # Título
        if title_input.text().strip():
            embed["title"] = title_input.text().strip()
            if title_url_input.text().strip():
                embed["url"] = title_url_input.text().strip()
        
        # Descripción
        if desc_input.toPlainText().strip():
            embed["description"] = desc_input.toPlainText().strip()
        
        # Color
        embed["color"] = selected_color[0]
        
        # Autor
        if author_name_input.text().strip():
            author = {"name": author_name_input.text().strip()}
            if author_url_input.text().strip():
                author["url"] = author_url_input.text().strip()
            if author_icon_input.text().strip():
                author["icon_url"] = author_icon_input.text().strip()
            embed["author"] = author
        
        # Imágenes
        if thumbnail_input.text().strip():
            embed["thumbnail"] = {"url": thumbnail_input.text().strip()}
        if image_input.text().strip():
            embed["image"] = {"url": image_input.text().strip()}
        
        # Footer
        if footer_text_input.text().strip():
            footer = {"text": footer_text_input.text().strip()}
            if footer_icon_input.text().strip():
                footer["icon_url"] = footer_icon_input.text().strip()
            embed["footer"] = footer
        
        # Timestamp
        if timestamp_check.isChecked():
            from datetime import datetime
            embed["timestamp"] = datetime.utcnow().isoformat() + "Z"
        
        # Campos
        fields = []
        for row in range(fields_table.rowCount()):
            name_item = fields_table.item(row, 0)
            value_item = fields_table.item(row, 1)
            checkbox = fields_table.cellWidget(row, 2)
            
            if name_item and value_item:
                name = name_item.text().strip()
                value = value_item.text().strip()
                if name and value:
                    field = {
                        "name": name,
                        "value": value,
                        "inline": checkbox.isChecked() if checkbox else False
                    }
                    fields.append(field)
        
        if fields:
            embed["fields"] = fields
        
        return embed
    
    def send_embed():
        """Envía el embed al webhook"""
        if not is_pro:
            QMessageBox.warning(widget, "🔒 PRO Requerido", get_text("advanced_tools", current_language))
            return
            
        webhook_url = webhook_input.text().strip()
        if not webhook_url:
            QMessageBox.warning(widget, "Error", "Por favor ingresa una URL de webhook")
            return
        
        if not webhook_url.startswith("http"):
            QMessageBox.warning(widget, "Error", "La URL del webhook no es válida")
            return
        
        embed = build_embed()
        if not embed:
            QMessageBox.warning(widget, "Error", "El embed está vacío. Agrega al menos un campo (título, descripción, etc.)")
            return
        
        payload = {"embeds": [embed]}
        
        try:
            response = requests.post(webhook_url, json=payload, timeout=10)
            if response.status_code == 204:
                QMessageBox.information(widget, "✓ Éxito", "Embed enviado correctamente a Discord!")
            elif response.status_code == 404:
                QMessageBox.warning(widget, "Error", "Webhook no encontrado. Verifica que la URL sea correcta.")
            else:
                QMessageBox.warning(widget, "Error", f"Error al enviar: {response.status_code}\n{response.text[:200]}")
        except requests.exceptions.Timeout:
            QMessageBox.critical(widget, "Error", "Tiempo de espera agotado. Verifica tu conexión.")
        except Exception as e:
            QMessageBox.critical(widget, "Error", f"Error de conexión: {str(e)}")
    
    def preview_json():
        """Muestra una vista previa del JSON"""
        embed = build_embed()
        if not embed:
            QMessageBox.warning(widget, "Vista Previa", "El embed está vacío.")
            return
        
        json_str = json.dumps(embed, indent=2, ensure_ascii=False)
        
        dialog = QMessageBox(widget)
        dialog.setWindowTitle("Vista Previa JSON")
        dialog.setText(f"<pre style='font-family: monospace;'>{json_str}</pre>")
        dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
        dialog.exec()
    
    send_btn.clicked.connect(send_embed)
    preview_btn.clicked.connect(preview_json)
    
    # Deshabilitar controles si no es PRO
    if not is_pro:
        webhook_input.setEnabled(False)
        title_input.setEnabled(False)
        desc_input.setEnabled(False)
        title_url_input.setEnabled(False)
        author_name_input.setEnabled(False)
        author_url_input.setEnabled(False)
        author_icon_input.setEnabled(False)
        thumbnail_input.setEnabled(False)
        image_input.setEnabled(False)
        footer_text_input.setEnabled(False)
        footer_icon_input.setEnabled(False)
        timestamp_check.setEnabled(False)
        fields_table.setEnabled(False)
        add_field_btn.setEnabled(False)
        remove_field_btn.setEnabled(False)
        send_btn.setEnabled(False)
        preview_btn.setEnabled(False)
        color_btn.setEnabled(False)
    
    action_layout.addStretch()
    action_layout.addWidget(preview_btn)
    action_layout.addWidget(send_btn)
    action_layout.addStretch()
    
    content_layout.addLayout(action_layout)
    content_layout.addStretch()
    
    content_widget.setLayout(content_layout)
    scroll.setWidget(content_widget)
    main_layout.addWidget(scroll)
    
    widget.setLayout(main_layout)
    
    return widget

