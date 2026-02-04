import sys
import json
import os
import requests
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, 
                             QGridLayout, QPushButton, QLabel, QFrame, QColorDialog,
                             QMenuBar, QMenu, QToolBar, QComboBox, QSpinBox, QDialog,
                             QDialogButtonBox, QFormLayout, QMessageBox, QFileDialog,
                             QSplitter)
from PySide6.QtCore import Qt, QMimeData, QSize, Signal
from PySide6.QtGui import QDrag, QPixmap, QIcon, QAction, QColor, QPalette

# --- CONFIGURAÇÕES ---
ICONS_DIR = "./assets/arasaac_icons"
INDEX_FILE = "./assets/arasaac_index.json"
BASE_URL = "https://api.arasaac.org/v1/pictograms"
LANG = "br"


class PictogramItem(QListWidgetItem):
    """Item da lista de busca com metadados do pictograma."""
    def __init__(self, picto_data):
        keywords = picto_data.get('keywords', [])
        
        if keywords and isinstance(keywords, list):
            name = keywords[0].get('keyword', 'Sem nome')
        else:
            name = 'Sem nome'
            
        super().__init__(name)
        
        self.picto_id = picto_data.get('_id')
        self.picto_name = name
        
        path = os.path.join(ICONS_DIR, f"{self.picto_id}_{self.picto_name}.png")
        if os.path.exists(path):
            self.setIcon(QIcon(path))


class BoardButton(QFrame):
    """Botão da Prancha customizado que aceita Drag & Drop com controle total de layout."""
    
    LABEL_POSITIONS = {
        "Embaixo": "bottom",
        "Em Cima": "top",
        "Esquerda": "left",
        "Direita": "right"
    }
    
    def __init__(self, row, col, label_position="bottom"):
        super().__init__()
        self.row = row
        self.col = col
        self.label_position = label_position
        self.setAcceptDrops(True)
        self.setMinimumSize(120, 120)
        self.setMaximumSize(140, 140)
        self.setCursor(Qt.PointingHandCursor)
        
        self.config = {
            "label": "",
            "speech": "",
            "color": "#FFFFFF",
            "has_icon": False,
            "icon_path": "",
            "is_hidden": False
        }
        
        # Cria os widgets internos
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setScaledContents(False)
        # Habilita transparência no QLabel
        self.icon_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self.icon_label.setStyleSheet("background: transparent;")
        
        self.text_label = QLabel("Vazio")
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setWordWrap(True)
        self.text_label.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 9pt;
                color: #333333;
                background: transparent;
            }
        """)
        
        # Cria o layout inicial
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(2, 2, 2, 2)
        self.main_layout.setSpacing(4)
        
        self.update_layout()
        self.update_style()

    def set_label_position(self, position):
        """Define a posição do label (bottom, top, left, right)"""
        self.label_position = position
        self.update_layout()

    def update_layout(self):
        """Reorganiza o layout baseado na posição do label"""
        # Remove todos os widgets do layout atual
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
        
        # Deleta o layout atual
        QWidget().setLayout(self.main_layout)
        
        # Cria o novo layout baseado na posição
        if self.label_position == "bottom":
            self.main_layout = QVBoxLayout(self)
            self.main_layout.addStretch(1)
            self.main_layout.addWidget(self.icon_label, 0)
            self.main_layout.addWidget(self.text_label, 0)
            self.text_label.setFixedHeight(20)
            self.text_label.setMinimumWidth(0)
            self.text_label.setMaximumWidth(16777215)
            self.icon_label.setMinimumHeight(0)
            self.icon_label.setMaximumHeight(80)
            
        elif self.label_position == "top":
            self.main_layout = QVBoxLayout(self)
            self.main_layout.addWidget(self.text_label, 0)
            self.main_layout.addWidget(self.icon_label, 0)
            self.main_layout.addStretch(1)
            self.text_label.setFixedHeight(20)
            self.text_label.setMinimumWidth(0)
            self.text_label.setMaximumWidth(16777215)
            self.icon_label.setMinimumHeight(0)
            self.icon_label.setMaximumHeight(16777215)
            
        elif self.label_position == "left":
            self.main_layout = QHBoxLayout(self)
            self.main_layout.addWidget(self.text_label, 0)
            self.main_layout.addWidget(self.icon_label, 0)
            self.main_layout.addStretch(1)
            self.text_label.setFixedWidth(30)
            self.text_label.setMinimumHeight(0)
            self.text_label.setMaximumHeight(16777215)
            self.icon_label.setMinimumWidth(0)
            self.icon_label.setMaximumWidth(16777215)
            
        elif self.label_position == "right":
            self.main_layout = QHBoxLayout(self)
            self.main_layout.addStretch(1)
            self.main_layout.addWidget(self.icon_label, 0)
            self.main_layout.addWidget(self.text_label, 0)
            self.text_label.setFixedWidth(30)
            self.text_label.setMinimumHeight(0)
            self.text_label.setMaximumHeight(16777215)
            self.icon_label.setMinimumWidth(0)
            self.icon_label.setMaximumWidth(16777215)
        
        self.main_layout.setContentsMargins(6, 6, 6, 6)
        self.main_layout.setSpacing(2)

    def update_style(self):
        """Atualiza o estilo visual do botão"""
        # Estilo do frame principal
        border_style = "2px solid #CCCCCC"
        if self.config["is_hidden"]:
            opacity = "opacity: 0.4;"
            self.setEnabled(False)
        else:
            opacity = ""
            self.setEnabled(True)
        
        frame_style = f"""
            BoardButton {{
                background-color: {self.config['color']};
                border: {border_style};
                border-radius: 12px;
                {opacity}
            }}
            BoardButton:hover {{
                border: 2px solid #2196F3;
                background-color: {self.adjust_color(self.config['color'], 1.05)};
            }}
        """
        
        self.setStyleSheet(frame_style)
        
        # Atualiza o texto
        self.text_label.setText(self.config["label"] if self.config["label"] else "Vazio")
        
        # Atualiza o ícone com suporte a transparência
        if self.config["icon_path"] and os.path.exists(self.config["icon_path"]):
            # Carrega o pixmap preservando o canal alpha
            pixmap = QPixmap(self.config["icon_path"])
            
            # Verifica se tem canal alpha e garante que seja preservado
            if pixmap.hasAlphaChannel():
                # Cria uma nova imagem com formato ARGB32 para garantir transparência
                scaled_pixmap = pixmap.scaled(
                    70, 70,
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
            else:
                scaled_pixmap = pixmap.scaled(
                    70, 70,
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
            
            self.icon_label.setPixmap(scaled_pixmap)
            self.icon_label.show()
        else:
            self.icon_label.clear()
            self.icon_label.hide()

    def adjust_color(self, hex_color, factor):
        """Ajusta o brilho da cor para efeitos hover/press"""
        try:
            color = QColor(hex_color)
            h, s, v, a = color.getHsv()
            v = min(255, int(v * factor))
            color.setHsv(h, s, v, a)
            return color.name()
        except:
            return hex_color

    def mousePressEvent(self, event):
        """Trata o clique do mouse"""
        if event.button() == Qt.LeftButton:
            # Efeito visual de clique
            original_color = self.config['color']
            self.setStyleSheet(f"""
                BoardButton {{
                    background-color: {self.adjust_color(original_color, 0.85)};
                    border: 2px solid #2196F3;
                    border-radius: 12px;
                }}
            """)
            # Aqui você pode adicionar a ação de fala (TTS) no futuro
            
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """Restaura o estilo após o clique"""
        self.update_style()
        super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.accept()
            self.setStyleSheet(self.styleSheet() + "border: 3px dashed #4CAF50;")

    def dragLeaveEvent(self, event):
        self.update_style()

    def dropEvent(self, event):
        data = json.loads(event.mimeData().text())
        self.config["label"] = data['name']
        self.config["speech"] = data['name']
        self.config["has_icon"] = True
        self.config["icon_path"] = os.path.join(ICONS_DIR, f"{data['id']}_{data['name']}.png")
        self.update_style()

    def contextMenuEvent(self, event):
        """Menu de contexto para editar o botão"""
        menu = QMenu(self)
        
        edit_action = menu.addAction("✏️ Editar")
        color_action = menu.addAction("🎨 Mudar Cor")
        clear_action = menu.addAction("🗑️ Limpar")
        hide_action = menu.addAction("👁️ Ocultar" if not self.config["is_hidden"] else "👁️ Mostrar")
        
        action = menu.exec(event.globalPos())
        
        if action == edit_action:
            self.edit_button()
        elif action == color_action:
            self.change_color()
        elif action == clear_action:
            self.clear_button()
        elif action == hide_action:
            self.toggle_visibility()

    def edit_button(self):
        """Abre diálogo para editar label e speech"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Botão")
        layout = QFormLayout()
        
        label_input = QLineEdit(self.config["label"])
        speech_input = QLineEdit(self.config["speech"])
        
        layout.addRow("Texto do Botão:", label_input)
        layout.addRow("Fala (Speech):", speech_input)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        
        dialog.setLayout(layout)
        
        if dialog.exec() == QDialog.Accepted:
            self.config["label"] = label_input.text()
            self.config["speech"] = speech_input.text()
            self.update_style()

    def change_color(self):
        """Abre diálogo para escolher cor"""
        color = QColorDialog.getColor(QColor(self.config["color"]), self)
        if color.isValid():
            self.config["color"] = color.name()
            self.update_style()

    def clear_button(self):
        """Limpa o botão"""
        self.config = {
            "label": "",
            "speech": "",
            "color": "#FFFFFF",
            "has_icon": False,
            "icon_path": "",
            "is_hidden": False
        }
        self.update_style()

    def toggle_visibility(self):
        """Alterna visibilidade do botão"""
        self.config["is_hidden"] = not self.config["is_hidden"]
        self.update_style()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AAC Board Builder - Sistema Educacional de CAA")
        self.resize(1024, 768)
        
        # Aplica estilo moderno à aplicação
        self.apply_modern_style()
        
        self.pictos_data = self.load_index()
        self.current_label_position = "bottom"
        self.grid_rows = 7
        self.grid_cols = 9
        
        # Cria a interface
        self.create_menu_bar()
        self.create_toolbar()
        self.create_main_ui()
        
        self.populate_list()

    def apply_modern_style(self):
        """Aplica um tema moderno e profissional a toda interface gráfica."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #F5F5F5;
            }
            QLabel {
                font-size: 11pt;
                font-weight: 600;
                color: #333333; 
                padding: 5px;
            }
            QLineEdit {
                padding: 5px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 12pt;
                background-color: white;
            }
            QLineEdit:focus {
                border: 2px solid #2196F3;
            }
            QListWidget {
                border: 2px solid #E0E0E0;
                border-radius: 8px;
                background-color: white;
                padding: 5px;
            }
            QListWidget::item {
                padding: 5px;
                border-radius: 4px;
            }
            QListWidget::item:hover {
                background-color: #E3F2FD;
            }
            QListWidget::item:selected {
                background-color: #2196F3;
                color: white;
            }
            QPushButton {
                padding: 8px 8px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 10pt;
            }
            QToolBar {
                background-color: #FAFAFA;
                border-bottom: 2px solid #E0E0E0;
                spacing: 5px;
                padding: 5px;
            }
            QComboBox {
                padding: 6px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                background-color: white;
                min-width: 150px;
            }
            QComboBox:hover {
                border: 2px solid #2196F3;
            }
            QSpinBox {
                padding: 6px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                background-color: white;
                min-width: 80px;
            }
        """)

    def create_menu_bar(self):
        """Cria a barra de menu"""
        menubar = self.menuBar()
        
        # Menu Arquivo
        file_menu = menubar.addMenu("📁 Arquivo")
        
        new_action = QAction("🆕 Nova Prancha", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.new_board)
        file_menu.addAction(new_action)
        
        open_action = QAction("📂 Abrir Prancha", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_board)
        file_menu.addAction(open_action)
        
        save_action = QAction("💾 Salvar Prancha", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_board)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        export_action = QAction("📤 Gerar Binário para SD Card", self)
        export_action.triggered.connect(self.export_binary)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("❌ Sair", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Menu Editar
        edit_menu = menubar.addMenu("✏️ Editar")
        
        clear_all = QAction("🗑️ Limpar Toda a Prancha", self)
        clear_all.triggered.connect(self.clear_all_buttons)
        edit_menu.addAction(clear_all)
        
        # Menu Visualizar
        view_menu = menubar.addMenu("👁️ Visualizar")
        
        zoom_in = QAction("🔍 Aumentar Zoom", self)
        zoom_in.setShortcut("Ctrl++")
        view_menu.addAction(zoom_in)
        
        zoom_out = QAction("🔍 Diminuir Zoom", self)
        zoom_out.setShortcut("Ctrl+-")
        view_menu.addAction(zoom_out)
        
        # Menu Ajuda
        help_menu = menubar.addMenu("❓ Ajuda")
        
        about_action = QAction("ℹ️ Sobre", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        update_lib = QAction("🔄 Atualizar Biblioteca ARASAAC", self)
        update_lib.triggered.connect(self.update_library)
        help_menu.addAction(update_lib)

    def create_toolbar(self):
        """Cria a toolbar com ferramentas rápidas"""
        toolbar = QToolBar("Ferramentas")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        self.addToolBar(toolbar)
        
        # Posição do Label
        toolbar.addWidget(QLabel(" Posição do Texto:"))
        self.label_position_combo = QComboBox()
        self.label_position_combo.addItems(["Embaixo", "Em Cima", "Esquerda", "Direita"])
        self.label_position_combo.currentTextChanged.connect(self.change_label_position)
        toolbar.addWidget(self.label_position_combo)
        
        toolbar.addSeparator()
        
        # Dimensões da Grade
        toolbar.addWidget(QLabel("  Linhas:"))
        self.rows_spin = QSpinBox()
        self.rows_spin.setMinimum(2)
        self.rows_spin.setMaximum(12)
        self.rows_spin.setValue(self.grid_rows)
        self.rows_spin.valueChanged.connect(self.update_grid_size)
        toolbar.addWidget(self.rows_spin)
        
        toolbar.addWidget(QLabel("  Colunas:"))
        self.cols_spin = QSpinBox()
        self.cols_spin.setMinimum(2)
        self.cols_spin.setMaximum(15)
        self.cols_spin.setValue(self.grid_cols)
        self.cols_spin.valueChanged.connect(self.update_grid_size)
        toolbar.addWidget(self.cols_spin)
        
        toolbar.addSeparator()
        
        # Botões de ação rápida
        save_btn = QPushButton("💾 Salvar")
        save_btn.clicked.connect(self.save_board)
        save_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        toolbar.addWidget(save_btn)
        
        export_btn = QPushButton("📤 Exportar")
        export_btn.clicked.connect(self.export_binary)
        export_btn.setStyleSheet("background-color: #2196F3; color: white;")
        toolbar.addWidget(export_btn)

    def create_main_ui(self):
        """Cria a interface principal"""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # Usa QSplitter para permitir redimensionamento
        splitter = QSplitter(Qt.Horizontal)
        
        # --- PAINEL ESQUERDO: BUSCA ---
        left_panel = QFrame()
        left_panel.setFrameShape(QFrame.StyledPanel)
        left_panel.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 10px;
                padding: 5px;
            }
        """)
        
        left_layout = QVBoxLayout(left_panel)
        
        # Título
        title_label = QLabel("📚 Biblioteca ARASAAC")
        title_label.setStyleSheet("font-size: 12pt; font-weight: bold; color: #2196F3;")
        left_layout.addWidget(title_label)
        
        # Barra de busca
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 Buscar pictograma (ex: casa, comer, água)...")
        self.search_bar.textChanged.connect(self.filter_pictos)
        left_layout.addWidget(self.search_bar)
        
        # Lista de pictogramas
        self.picto_list = QListWidget()
        self.picto_list.setIconSize(QSize(50, 50))
        self.picto_list.setDragEnabled(True)
        self.picto_list.startDrag = self.start_picto_drag
        left_layout.addWidget(self.picto_list)
        
        # Info
        info_label = QLabel("💡 Arraste os pictogramas para a prancha")
        info_label.setStyleSheet("font-size: 9pt; color: #666; font-weight: normal;")
        left_layout.addWidget(info_label)
        
        # --- PAINEL DIREITO: PRANCHA ---
        right_panel = QFrame()
        right_panel.setFrameShape(QFrame.StyledPanel)
        right_panel.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 10px;
                padding: 5px;
            }
        """)
        
        right_layout = QVBoxLayout(right_panel)
        
        # Título
        board_title = QLabel("🎨 Editor de Prancha CAA")
        board_title.setStyleSheet("font-size: 14pt; font-weight: bold; color: #2196F3;")
        right_layout.addWidget(board_title)
        
        # Container da grade com scroll
        grid_container = QWidget()
        self.grid_layout = QGridLayout(grid_container)
        self.grid_layout.setSpacing(5)
        
        # Cria a matriz inicial
        self.buttons = []
        self.create_grid()
        
        right_layout.addWidget(grid_container, 1)
        
        # Adiciona os painéis ao splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        
        # Layout principal
        main_layout = QVBoxLayout(main_widget)
        main_layout.addWidget(splitter)
        main_layout.setContentsMargins(10, 10, 10, 10)

    def create_grid(self):
        """Cria ou recria a grade de botões"""
        # Limpa botões existentes
        for btn in self.buttons:
            self.grid_layout.removeWidget(btn)
            btn.deleteLater()
        self.buttons.clear()
        
        # Cria novos botões
        for r in range(self.grid_rows):
            for c in range(self.grid_cols):
                btn = BoardButton(r, c, self.current_label_position)
                self.grid_layout.addWidget(btn, r, c)
                self.buttons.append(btn)

    def update_grid_size(self):
        """Atualiza o tamanho da grade"""
        self.grid_rows = self.rows_spin.value()
        self.grid_cols = self.cols_spin.value()
        
        reply = QMessageBox.question(
            self,
            "Confirmar Alteração",
            f"Deseja realmente alterar a grade para {self.grid_rows}x{self.grid_cols}?\nIsso irá limpar a prancha atual.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.create_grid()

    def change_label_position(self, position_text):
        """Altera a posição do label em todos os botões"""
        position = BoardButton.LABEL_POSITIONS.get(position_text, "bottom")
        self.current_label_position = position
        
        for btn in self.buttons:
            btn.set_label_position(position)

    def _download_index_file(self):
        try:
            QMessageBox.information(self, "Download", "Baixando biblioteca da API ARASAAC... Aguarde.")
            api_url = f"{BASE_URL}/all/{LANG}"
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            
            pictos = response.json()
            
            os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
            with open(INDEX_FILE, 'w', encoding='utf-8') as f:
                json.dump(pictos, f, ensure_ascii=False, indent=4)
            
            QMessageBox.information(self, "Sucesso", "Download concluído e arquivo salvo!")
            return pictos
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao buscar lista da API: {e}")
            return []

    def load_index(self):
        if os.path.exists(INDEX_FILE):
            with open(INDEX_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return self._download_index_file()

    def populate_list(self, filter_text=""):
        self.picto_list.clear()
        count = 0
        search_term = filter_text.lower()
        
        for p in self.pictos_data:
            keywords_list = p.get('keywords', [])
            match = any(search_term in str(kw.get('keyword', '')).lower() for kw in keywords_list)
            
            if match:
                self.picto_list.addItem(PictogramItem(p))
                count += 1
                
            if count > 100:
                break

    def filter_pictos(self):
        self.populate_list(self.search_bar.text())

    def start_picto_drag(self, supported_actions):
        item = self.picto_list.currentItem()
        if not item:
            return
        
        drag = QDrag(self)
        mime = QMimeData()
        data = {"id": item.picto_id, "name": item.picto_name}
        mime.setText(json.dumps(data))
        drag.setMimeData(mime)
        drag.exec(Qt.MoveAction)

    # --- AÇÕES DO MENU ---
    
    def new_board(self):
        reply = QMessageBox.question(
            self,
            "Nova Prancha",
            "Deseja criar uma nova prancha? Todas as alterações não salvas serão perdidas.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.create_grid()

    def open_board(self):
        QMessageBox.information(self, "Em Desenvolvimento", "Funcionalidade de abrir prancha em desenvolvimento.")

    def save_board(self):
        QMessageBox.information(self, "Em Desenvolvimento", "Funcionalidade de salvar prancha em desenvolvimento.")

    def export_binary(self):
        """
        Gera o arquivo config.json formatado para leitura no ESP32-P4.
        Mapeia os botões da grade para a estrutura lida pelo firmware C.
        """
        # Define o local onde o arquivo será salvo (pode ser direto no SD ou pasta local)
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Configuração para o SD Card", "config.json", "JSON Files (*.json)"
        )
        
        if not file_path:
            return

        # Estrutura raiz esperada pelo firmware C em caasdcard.c
        board_export = {
            "title": "Prancha do Miguel",
            "buttons": []
        }

        # Percorre a lista de botões da prancha
        for btn in self.buttons:
            # Pegamos o caminho local e adaptamos para o caminho que existirá no SD
            # No PC o editor usa .png, no ESP32 usamos os arquivos .bin convertidos
            raw_icon_path = btn.config["icon_path"]
            
            # Limpeza do caminho: removemos o prefixo './assets/' local 
            # e garantimos que a extensão seja .bin para o LVGL 9 no ESP32
            if btn.config["has_icon"]:
                # Exemplo: de './assets/arasaac_icons/123_casa.png' 
                # para 'assets/images/pictos/pessoas/123_casa.bin'
                # O ESP32 adicionará o prefixo de drive (ex: Z:/sdcard/) automaticamente
                sd_icon_path = os.path.basename(raw_icon_path).replace(".png", ".bin")
                # Você deve colocar no caminho relativo que configurou no firmware
                final_icon_path = f"images/pictos/{sd_icon_path}"
            else:
                final_icon_path = ""

            # Monta o objeto individual do botão seguindo a struct aac_btn_data_t
            button_data = {
                "label": btn.config["label"],
                "speech": btn.config["speech"],
                "color": btn.config["color"],
                "has_icon": btn.config["has_icon"],
                "icon_path": final_icon_path
            }
            
            board_export["buttons"].append(button_data)

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(board_export, f, ensure_ascii=False, indent=4)
            
            QMessageBox.information(
                self, "Exportação Concluída", 
                f"Arquivo exportado com sucesso para:\n{file_path}\n\n"
                "Lembre-se de converter os PNGs para .bin e copiá-los para o SD Card."
            )
        except Exception as e:
            QMessageBox.critical(self, "Erro na Exportação", f"Não foi possível salvar o arquivo: {e}")

    def clear_all_buttons(self):
        reply = QMessageBox.question(
            self,
            "Limpar Prancha",
            "Deseja realmente limpar toda a prancha?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            for btn in self.buttons:
                btn.clear_button()

    def show_about(self):
        QMessageBox.about(
            self,
            "Sobre o AAC Board Builder",
            """<h2>AAC Board Builder</h2>
            <p><b>Versão:</b> 1.0.0</p>
            <p><b>Descrição:</b> Sistema educacional para criação de pranchas de Comunicação Alternativa e Aumentativa (CAA)</p>
            <p><b>Desenvolvido para:</b> ESP32-P4 Evaluation Board</p>
            <p><b>Pictogramas:</b> ARASAAC</p>
            <p>Os símbolos pictográficos usados são propriedade do Governo de Aragão e foram criados por Sérgio Palao para ARASAAC (http://www.arasaac.org),
            que os distribui sob uma Licença Creative Commons BY-NC-SA.</p>
            <p><b>Desenvolvido por:</b>Felipe Caetano - felipecmelo@gmail.com</p>
            """
        )

    def update_library(self):
        reply = QMessageBox.question(
            self,
            "Atualizar Biblioteca",
            "Deseja baixar a versão mais recente da biblioteca ARASAAC?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.pictos_data = self._download_index_file()
            self.populate_list()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("AAC Board Builder")
    app.setOrganizationName("HMF Systems")
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())