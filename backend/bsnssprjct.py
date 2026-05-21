import sys
import os
import json
import re
import shutil
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
                             QLineEdit, QPushButton, QTextEdit, QTableWidget,
                             QTableWidgetItem, QFileDialog, QMessageBox, 
                             QGroupBox, QSpinBox, QDoubleSpinBox, QFormLayout,
                             QListWidget, QListWidgetItem, QTabBar, QScrollArea, QPushButton)
from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPainter, QColor, QTransform, QPixmap, QBrush, QPen

# ============= НАСТРОЙКИ ПУТЕЙ =============
# Получаем путь к папке, где находится программа
PROGRAM_DIR = os.path.dirname(os.path.abspath(__file__))

# Создаем папку для данных, если её нет
DATA_DIR = os.path.join(PROGRAM_DIR, "app_data")
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# Создаем папку для изображений внутри папки данных
IMAGES_DIR = os.path.join(DATA_DIR, "product_images")
if not os.path.exists(IMAGES_DIR):
    os.makedirs(IMAGES_DIR)

# Пути к файлам базы данных
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")
SALES_FILE = os.path.join(DATA_DIR, "sales.json")

# Выводим информацию о путях при запуске
print("=" * 50)
print("📁 ПУТИ СОХРАНЕНИЯ ДАННЫХ:")
print(f"📂 Папка программы: {PROGRAM_DIR}")
print(f"📂 Папка данных: {DATA_DIR}")
print(f"🖼️ Папка изображений: {IMAGES_DIR}")
print(f"📦 Файл товаров: {PRODUCTS_FILE}")
print(f"💰 Файл продаж: {SALES_FILE}")
print("=" * 50)
# ===========================================

class VerticalTabBar(QTabBar):
    """Вертикальная панель вкладок с повернутым текстом"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDrawBase(False)
        
    def tabSizeHint(self, index):
        """Устанавливаем размер вкладок"""
        size = super().tabSizeHint(index)
        return QSize(size.height() + 20, size.width() + 10)
    
    def paintEvent(self, event):
        """Отрисовываем вкладки с повернутым текстом"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        for i in range(self.count()):
            if i >= self.count():
                break
                
            rect = self.tabRect(i)
            if not rect.isValid():
                continue
                
            text = self.tabText(i)
            is_selected = (i == self.currentIndex())
            
            # Рисуем фон вкладки с скругленными углами
            painter.save()
            
            # Создаем путь для скругленного прямоугольника
            from PyQt5.QtCore import QRectF
            rounded_rect = QRectF(rect)
            radius = 15
            
            # Рисуем фон
            if is_selected:
                painter.setBrush(QBrush(QColor(255, 215, 0)))
                painter.setPen(QPen(QColor(255, 215, 0), 1))
            else:
                painter.setBrush(QBrush(QColor(60, 60, 60)))
                painter.setPen(QPen(QColor(80, 80, 80), 1))
            
            painter.drawRoundedRect(rounded_rect, radius, radius)
            
            # Поворачиваем текст
            painter.translate(rect.center())
            painter.rotate(0)
            painter.translate(-rect.center())
            
            # Рисуем текст
            if is_selected:
                painter.setPen(QColor(0, 0, 0))
            else:
                painter.setPen(QColor(255, 255, 255))
            
            font = painter.font()
            font.setPointSize(11)
            font.setBold(True)
            painter.setFont(font)
            
            # Рисуем текст по центру
            painter.drawText(rect, Qt.AlignCenter, text)
            
            painter.restore()
        
        painter.end()


class CustomTabWidget(QTabWidget):
    """Кастомный виджет вкладок с вертикальным расположением"""
    def __init__(self):
        super().__init__()
        # Создаем вертикальную панель вкладок
        self.tab_bar = VerticalTabBar()
        self.setTabBar(self.tab_bar)
        # Устанавливаем вкладки слева
        self.setTabPosition(QTabWidget.West)
        
        # Общий стиль с скругленными углами
        self.setStyleSheet("""
            QTabWidget::pane {
                border: 2px solid #ffd700;
                border-radius: 15px;
                background-color: #2d2d2d;
            }
            
            QTabBar::tab {
                min-width: 130px;
                min-height: 60px;
                margin: 3px;
                border-radius: 15px;
            }
        """)


class ImageWidget(QWidget):
    """Виджет для отображения изображения с возможностью вставки"""
    image_changed = pyqtSignal(str)  # Сигнал об изменении изображения
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.initUI()
        self.current_image_path = None
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumHeight(250)
        self.image_label.setStyleSheet("""
            QLabel {
                border: 2px dashed #ffd700;
                border-radius: 15px;
                background-color: #3a3a3a;
                color: #ffffff;
                padding: 20px;
            }
        """)
        self.image_label.setText("📸 Нет изображения\n\nНажмите 'Выбрать файл' или\nCtrl+V для вставки\n\nПоддерживаются: PNG, JPG, JPEG, BMP, GIF")
        self.image_label.setWordWrap(True)
        
        # Кнопка для выбора файла
        self.select_button = QPushButton("📁 Выбрать файл изображения")
        self.select_button.setMinimumHeight(35)
        self.select_button.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        self.select_button.clicked.connect(self.select_image_file)
        
        layout.addWidget(self.image_label)
        layout.addWidget(self.select_button)
        self.setLayout(layout)
        
        # Включаем возможность вставки
        self.setAcceptDrops(True)
        
    def select_image_file(self):
        """Открыть диалог выбора файла изображения"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "",
            "Изображения (*.png *.jpg *.jpeg *.bmp *.gif);;Все файлы (*.*)"
        )
        if file_path:
            self.copy_and_set_image(file_path)
    
    def copy_and_set_image(self, file_path):
        """Копирует изображение в папку проекта и устанавливает его"""
        try:
            # Используем глобальную папку для изображений
            global IMAGES_DIR
            if not os.path.exists(IMAGES_DIR):
                os.makedirs(IMAGES_DIR)
            
            # Генерируем уникальное имя файла
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = os.path.basename(file_path)
            name, ext = os.path.splitext(filename)
            new_filename = f"{name}_{timestamp}{ext}"
            new_path = os.path.join(IMAGES_DIR, new_filename)
            
            # Копируем файл
            shutil.copy2(file_path, new_path)
            
            # Устанавливаем изображение
            if self.set_image(new_path):
                QMessageBox.information(self, "Успех", "Изображение успешно добавлено!")
                self.image_changed.emit(new_path)
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось загрузить изображение")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изображение: {str(e)}")
    
    def set_image(self, image_path):
        """Устанавливает изображение из файла"""
        if image_path and os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                # Масштабируем изображение с сохранением пропорций
                scaled_pixmap = pixmap.scaled(300, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.image_label.setPixmap(scaled_pixmap)
                self.current_image_path = image_path
                return True
        return False
    
    def clear_image(self):
        """Очищает изображение"""
        self.image_label.clear()
        self.image_label.setText("📸 Нет изображения\n\nНажмите 'Выбрать файл' или\nCtrl+V для вставки\n\nПоддерживаются: PNG, JPG, JPEG, BMP, GIF")
        self.current_image_path = None
        self.image_changed.emit("")
    
    def get_image_path(self):
        """Возвращает путь к текущему изображению"""
        return self.current_image_path
    
    def keyPressEvent(self, event):
        """Обработка нажатия клавиш Ctrl+V для вставки"""
        if event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_V:
            self.paste_from_clipboard()
        super().keyPressEvent(event)
    
    def paste_from_clipboard(self):
        """Вставка изображения из буфера обмена"""
        clipboard = QApplication.clipboard()
        pixmap = clipboard.pixmap()
        
        if not pixmap.isNull():
            # Создаем уникальное имя файла
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"image_{timestamp}.png"
            
            # Используем глобальную папку для изображений
            global IMAGES_DIR
            if not os.path.exists(IMAGES_DIR):
                os.makedirs(IMAGES_DIR)
            
            filepath = os.path.join(IMAGES_DIR, filename)
            
            # Сохраняем изображение
            if pixmap.save(filepath, "PNG"):
                self.set_image(filepath)
                QMessageBox.information(self, "Успех", "Изображение вставлено из буфера обмена!")
                self.image_changed.emit(filepath)
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось сохранить изображение")
        else:
            QMessageBox.warning(self, "Ошибка", "В буфере обмена нет изображения")
    
    def dragEnterEvent(self, event):
        """Обработка перетаскивания файлов"""
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()
    
    def dropEvent(self, event):
        """Обработка сброса файлов"""
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        for file_path in files:
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                self.copy_and_set_image(file_path)
                break


class CalculatorWidget(QWidget):
    """Вкладка калькулятора с увеличенными кнопками"""
    def __init__(self):
        super().__init__()
        self.initUI()
        self.current_expression = ""
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Поле для отображения выражения и результата
        self.display = QTextEdit()
        self.display.setReadOnly(True)
        self.display.setMaximumHeight(150)
        self.display.setMinimumHeight(120)
        self.display.setFont(QFont("Arial", 18, QFont.Bold))
        self.display.setStyleSheet("""
            QTextEdit {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 2px solid #ffd700;
                border-radius: 15px;
                padding: 10px;
            }
        """)
        layout.addWidget(self.display)
        
        # Создаем сетку кнопок
        buttons_grid = QGridLayout()
        buttons_grid.setSpacing(10)
        
        # Кнопки калькулятора
        buttons = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2), ('/', 0, 3),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2), ('*', 1, 3),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2), ('-', 2, 3),
            ('0', 3, 0), ('.', 3, 1), ('=', 3, 2), ('+', 3, 3),
            ('C', 4, 0), ('(', 4, 1), (')', 4, 2), ('←', 4, 3)
        ]
        
        for btn_text, row, col in buttons:
            button = QPushButton(btn_text)
            button.setFixedSize(80, 60)
            button.setFont(QFont("Arial", 16, QFont.Bold))
            
            # Стили для разных типов кнопок с скругленными углами
            if btn_text == '=':
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #ffd700;
                        color: #000000;
                        border: 2px solid #ffaa00;
                        border-radius: 15px;
                    }
                    QPushButton:hover {
                        background-color: #ffed4a;
                    }
                    QPushButton:pressed {
                        background-color: #e6b800;
                    }
                """)
            elif btn_text in ['C', '←']:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #dc3545;
                        color: #ffffff;
                        border: 2px solid #c82333;
                        border-radius: 15px;
                    }
                    QPushButton:hover {
                        background-color: #c82333;
                    }
                    QPushButton:pressed {
                        background-color: #a71d2a;
                    }
                """)
            elif btn_text in ['+', '-', '*', '/']:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #007bff;
                        color: #ffffff;
                        border: 2px solid #0056b3;
                        border-radius: 15px;
                    }
                    QPushButton:hover {
                        background-color: #0056b3;
                    }
                    QPushButton:pressed {
                        background-color: #003d80;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #3a3a3a;
                        color: #ffffff;
                        border: 2px solid #4a4a4a;
                        border-radius: 15px;
                    }
                    QPushButton:hover {
                        background-color: #4a4a4a;
                    }
                    QPushButton:pressed {
                        background-color: #2a2a2a;
                    }
                """)
            
            button.clicked.connect(self.button_clicked)
            buttons_grid.addWidget(button, row, col)
        
        layout.addLayout(buttons_grid)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def button_clicked(self):
        button = self.sender()
        text = button.text()
        
        if text == '=':
            self.calculate()
        elif text == 'C':
            self.current_expression = ""
            self.display.setText("")
        elif text == '←':
            self.current_expression = self.current_expression[:-1]
            self.display.setText(self.current_expression)
        else:
            self.current_expression += text
            self.display.setText(self.current_expression)
    
    def calculate(self):
        expression = self.current_expression
        
        if not re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', expression):
            self.display.setText("Ошибка: недопустимые символы")
            return
        
        try:
            result = eval(expression)
            self.display.setText(f"{expression} = {result}")
            self.current_expression = str(result)
        except ZeroDivisionError:
            self.display.setText("Ошибка: деление на ноль")
        except:
            self.display.setText("Ошибка: неверное выражение")


class DatabaseWidget(QWidget):
    """Вкладка управления базой данных товаров с поддержкой изображений"""
    data_changed = pyqtSignal()  # Сигнал об изменении данных
    
    def __init__(self):
        super().__init__()
        self.data_file = PRODUCTS_FILE  # Используем глобальный путь
        self.products = self.load_data()
        self.initUI()
        
    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def save_data(self):
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.products, f, ensure_ascii=False, indent=2)
        self.data_changed.emit()  # Сигнализируем об изменении данных
    
    def initUI(self):
        main_layout = QHBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Левая часть - форма и список
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)
        
        # Форма для добавления/редактирования товара
        form_group = QGroupBox("Добавить/Редактировать товар")
        form_group.setFont(QFont("Arial", 12, QFont.Bold))
        form_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #ffd700;
                border-radius: 15px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffd700;
            }
        """)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.name_input = QLineEdit()
        self.name_input.setMinimumHeight(35)
        self.name_input.setStyleSheet("padding: 8px; border: 1px solid #4a4a4a; border-radius: 8px; background-color: #2d2d2d; color: #ffffff;")
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 1000000)
        self.price_input.setPrefix("₽ ")
        self.price_input.setMinimumHeight(35)
        self.price_input.setStyleSheet("background-color: #2d2d2d; color: #ffffff; border: 1px solid #4a4a4a; border-radius: 8px; padding: 5px;")
        
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(0, 1000000)
        self.quantity_input.setMinimumHeight(35)
        self.quantity_input.setStyleSheet("background-color: #2d2d2d; color: #ffffff; border: 1px solid #4a4a4a; border-radius: 8px; padding: 5px;")
        
        form_layout.addRow(QLabel("Название:"), self.name_input)
        form_layout.addRow(QLabel("Цена:"), self.price_input)
        form_layout.addRow(QLabel("Количество:"), self.quantity_input)
        
        # Кнопки для формы
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        
        self.add_button = QPushButton("➕ Добавить")
        self.add_button.setMinimumHeight(40)
        self.add_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.add_button.clicked.connect(self.add_product)
        
        self.update_button = QPushButton("✏️ Обновить")
        self.update_button.setMinimumHeight(40)
        self.update_button.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        self.update_button.clicked.connect(self.update_product)
        
        self.delete_button = QPushButton("🗑️ Удалить")
        self.delete_button.setMinimumHeight(40)
        self.delete_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        self.delete_button.clicked.connect(self.delete_product)
        
        buttons_layout.addWidget(self.add_button)
        buttons_layout.addWidget(self.update_button)
        buttons_layout.addWidget(self.delete_button)
        
        form_layout.addRow("", buttons_layout)
        form_group.setLayout(form_layout)
        left_layout.addWidget(form_group)
        
        # Список товаров
        left_layout.addWidget(QLabel("📋 Список товаров:"))
        self.product_list = QListWidget()
        self.product_list.setMinimumHeight(250)
        self.product_list.setStyleSheet("""
            QListWidget {
                border: 2px solid #ffd700;
                border-radius: 15px;
                padding: 10px;
                background-color: #2d2d2d;
                color: #ffffff;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 8px;
            }
            QListWidget::item:selected {
                background-color: #ffd700;
                color: black;
            }
            QListWidget::item:hover {
                background-color: #4a4a4a;
            }
        """)
        self.product_list.itemClicked.connect(self.on_product_selected)
        left_layout.addWidget(self.product_list)
        
        # Кнопка очистки базы
        self.clear_button = QPushButton("⚠️ Очистить всю базу данных")
        self.clear_button.setMinimumHeight(45)
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #ffc107;
                color: #000000;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e0a800;
            }
        """)
        self.clear_button.clicked.connect(self.clear_database)
        left_layout.addWidget(self.clear_button)
        
        left_widget.setLayout(left_layout)
        
        # Правая часть - виджет изображения
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        image_group = QGroupBox("🖼️ Изображение товара")
        image_group.setFont(QFont("Arial", 12, QFont.Bold))
        image_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #ffd700;
                border-radius: 15px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffd700;
            }
        """)
        
        image_layout = QVBoxLayout()
        self.image_widget = ImageWidget()
        image_layout.addWidget(self.image_widget)
        
        # Кнопка для очистки изображения
        clear_image_button = QPushButton("🗑️ Очистить изображение")
        clear_image_button.setMinimumHeight(35)
        clear_image_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        clear_image_button.clicked.connect(self.clear_image)
        image_layout.addWidget(clear_image_button)
        
        image_group.setLayout(image_layout)
        right_layout.addWidget(image_group)
        right_widget.setLayout(right_layout)
        
        # Добавляем виджеты в основной layout
        main_layout.addWidget(left_widget, 2)
        main_layout.addWidget(right_widget, 1)
        
        self.setLayout(main_layout)
        self.refresh_product_list()
    
    def refresh_product_list(self):
        self.product_list.clear()
        for i, product in enumerate(self.products):
            item_text = f"{product['name']}\n{product['quantity']} шт. - {product['price']}₽"
            if product.get('photo') and os.path.exists(product['photo']):
                item_text += " 📷"
            self.product_list.addItem(item_text)
            self.product_list.item(self.product_list.count() - 1).setData(Qt.UserRole, i)
    
    def add_product(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите название товара")
            return
        
        photo_path = self.image_widget.get_image_path()
        
        product = {
            'name': name,
            'price': self.price_input.value(),
            'quantity': self.quantity_input.value(),
            'photo': photo_path if photo_path else None
        }
        
        self.products.append(product)
        self.save_data()
        self.refresh_product_list()
        self.clear_form()
        QMessageBox.information(self, "Успех", f"Товар '{name}' добавлен!")
    
    def on_product_selected(self, item):
        index = item.data(Qt.UserRole)
        product = self.products[index]
        self.name_input.setText(product['name'])
        self.price_input.setValue(product['price'])
        self.quantity_input.setValue(product['quantity'])
        if product.get('photo') and os.path.exists(product['photo']):
            self.image_widget.set_image(product['photo'])
        else:
            self.image_widget.clear_image()
        self.current_index = index
    
    def update_product(self):
        if hasattr(self, 'current_index'):
            photo_path = self.image_widget.get_image_path()
            self.products[self.current_index] = {
                'name': self.name_input.text().strip(),
                'price': self.price_input.value(),
                'quantity': self.quantity_input.value(),
                'photo': photo_path if photo_path else None
            }
            self.save_data()
            self.refresh_product_list()
            self.clear_form()
            QMessageBox.information(self, "Успех", "Товар обновлен!")
    
    def delete_product(self):
        if hasattr(self, 'current_index'):
            product = self.products[self.current_index]
            reply = QMessageBox.question(self, "Подтверждение", 
                                        f"Удалить товар '{product['name']}'?",
                                        QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.products.pop(self.current_index)
                self.save_data()
                self.refresh_product_list()
                self.clear_form()
                QMessageBox.information(self, "Успех", "Товар удален!")
    
    def clear_form(self):
        self.name_input.clear()
        self.price_input.setValue(0)
        self.quantity_input.setValue(0)
        self.image_widget.clear_image()
        if hasattr(self, 'current_index'):
            delattr(self, 'current_index')
    
    def clear_image(self):
        if hasattr(self, 'current_index'):
            self.products[self.current_index]['photo'] = None
            self.save_data()
            self.refresh_product_list()
        self.image_widget.clear_image()
        QMessageBox.information(self, "Успех", "Изображение очищено!")
    
    def clear_database(self):
        reply = QMessageBox.question(self, "Подтверждение", 
                                    "Вы уверены, что хотите очистить всю базу данных?",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.products = []
            self.save_data()
            self.refresh_product_list()
            self.clear_form()
            QMessageBox.information(self, "Успех", "База данных очищена!")


class SalesWidget(QWidget):
    """Вкладка продаж"""
    def __init__(self, db_widget):
        super().__init__()
        self.db_widget = db_widget
        self.sales_file = SALES_FILE  # Используем глобальный путь
        self.sales = self.load_sales()
        self.initUI()
        
        # Подключаем сигнал об изменении данных в базе
        self.db_widget.data_changed.connect(self.refresh_product_list)
        
    def load_sales(self):
        if os.path.exists(self.sales_file):
            try:
                with open(self.sales_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def save_sales(self):
        with open(self.sales_file, 'w', encoding='utf-8') as f:
            json.dump(self.sales, f, ensure_ascii=False, indent=2)
    
    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Форма продажи
        sales_group = QGroupBox("💰 Оформление продажи")
        sales_group.setFont(QFont("Arial", 12, QFont.Bold))
        sales_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #ffd700;
                border-radius: 15px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffd700;
            }
        """)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.product_combo = QListWidget()
        self.product_combo.setMaximumHeight(120)
        self.product_combo.setSelectionMode(QListWidget.SingleSelection)
        self.product_combo.setStyleSheet("""
            QListWidget {
                border: 1px solid #4a4a4a;
                border-radius: 8px;
                background-color: #2d2d2d;
                color: #ffffff;
            }
            QListWidget::item {
                padding: 8px;
            }
            QListWidget::item:selected {
                background-color: #ffd700;
                color: black;
                border-radius: 5px;
            }
            QListWidget::item:hover {
                background-color: #4a4a4a;
            }
        """)
        self.refresh_product_list()
        
        self.sold_quantity = QSpinBox()
        self.sold_quantity.setRange(1, 999999)
        self.sold_quantity.setMinimumHeight(35)
        self.sold_quantity.setStyleSheet("background-color: #2d2d2d; color: #ffffff; border: 1px solid #4a4a4a; border-radius: 8px; padding: 5px;")
        
        self.add_sale_button = QPushButton("✅ Добавить продажу")
        self.add_sale_button.setMinimumHeight(45)
        self.add_sale_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.add_sale_button.clicked.connect(self.add_sale)
        
        # Кнопка обновления списка товаров
        self.refresh_list_button = QPushButton("🔄 Обновить список товаров")
        self.refresh_list_button.setMinimumHeight(35)
        self.refresh_list_button.setStyleSheet("""
            QPushButton {
                background-color: #17a2b8;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138496;
            }
        """)
        self.refresh_list_button.clicked.connect(self.refresh_product_list)
        
        form_layout.addRow(QLabel("Выберите товар:"), self.product_combo)
        form_layout.addRow(QLabel("Количество:"), self.sold_quantity)
        form_layout.addRow("", self.add_sale_button)
        form_layout.addRow("", self.refresh_list_button)
        
        sales_group.setLayout(form_layout)
        layout.addWidget(sales_group)
        
        # Таблица продаж
        layout.addWidget(QLabel("📜 История продаж:"))
        self.sales_table = QTableWidget()
        self.sales_table.setColumnCount(6)
        self.sales_table.setHorizontalHeaderLabels(["Дата", "Товар", "Кол-во", "Цена за шт.", "Выручка", "Остаток"])
        self.sales_table.setStyleSheet("""
            QTableWidget {
                border: 2px solid #ffd700;
                border-radius: 15px;
                gridline-color: #4a4a4a;
                background-color: #2d2d2d;
                color: #ffffff;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QHeaderView::section {
                background-color: #ffd700;
                padding: 8px;
                border: 1px solid #4a4a4a;
                font-weight: bold;
                color: #000000;
            }
        """)
        layout.addWidget(self.sales_table)
        
        # Кнопки экспорта
        export_layout = QHBoxLayout()
        export_layout.setSpacing(10)
        
        self.export_button = QPushButton("📊 Экспорт в Excel (CSV)")
        self.export_button.setMinimumHeight(40)
        self.export_button.setStyleSheet("""
            QPushButton {
                background-color: #17a2b8;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138496;
            }
        """)
        self.export_button.clicked.connect(self.export_to_excel)
        
        self.refresh_button = QPushButton("🔄 Обновить таблицу")
        self.refresh_button.setMinimumHeight(40)
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #ffc107;
                color: #000000;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e0a800;
            }
        """)
        self.refresh_button.clicked.connect(self.refresh_sales_table)
        
        export_layout.addWidget(self.export_button)
        export_layout.addWidget(self.refresh_button)
        layout.addLayout(export_layout)
        
        self.setLayout(layout)
        self.refresh_sales_table()
    
    def refresh_product_list(self):
        """Обновляет список товаров для продажи"""
        self.product_combo.clear()
        products_with_stock = [p for p in self.db_widget.products if p['quantity'] > 0]
        
        if not products_with_stock:
            self.product_combo.addItem("Нет товаров в наличии")
            item = self.product_combo.item(0)
            item.setFlags(Qt.NoItemFlags)  # Делаем элемент невыбираемым
        else:
            for product in products_with_stock:
                item = QListWidgetItem(f"{product['name']} - {product['quantity']} шт. - {product['price']}₽")
                item.setData(Qt.UserRole, product)
                self.product_combo.addItem(item)
    
    def add_sale(self):
        if not self.product_combo.selectedItems():
            QMessageBox.warning(self, "Ошибка", "Выберите товар для продажи")
            return
        
        selected = self.product_combo.selectedItems()[0]
        product = selected.data(Qt.UserRole)
        
        if not product:
            QMessageBox.warning(self, "Ошибка", "Выберите корректный товар")
            return
        
        quantity = self.sold_quantity.value()
        
        if quantity <= 0:
            QMessageBox.warning(self, "Ошибка", "Количество должно быть больше 0")
            return
        
        if quantity > product['quantity']:
            QMessageBox.warning(self, "Ошибка", f"Недостаточно товара. Доступно: {product['quantity']} шт.")
            return
        
        sale = {
            'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'product_name': product['name'],
            'quantity': quantity,
            'price': product['price'],
            'revenue': quantity * product['price'],
            'remaining': product['quantity'] - quantity
        }
        
        # Обновляем количество товара в базе
        for p in self.db_widget.products:
            if p['name'] == product['name']:
                p['quantity'] -= quantity
                break
        
        self.db_widget.save_data()  # Сохраняем изменения в базе
        self.sales.append(sale)
        self.save_sales()
        
        # Обновляем интерфейс
        self.refresh_product_list()
        self.refresh_sales_table()
        
        QMessageBox.information(self, "Успех", 
                               f"Продажа оформлена!\n\n"
                               f"Товар: {product['name']}\n"
                               f"Количество: {quantity} шт.\n"
                               f"Выручка: {sale['revenue']}₽\n"
                               f"Остаток: {p['quantity']} шт.")
    
    def refresh_sales_table(self):
        """Обновляет таблицу продаж"""
        self.sales_table.setRowCount(len(self.sales))
        
        for i, sale in enumerate(reversed(self.sales)):  # Показываем последние продажи сверху
            self.sales_table.setItem(i, 0, QTableWidgetItem(sale['date']))
            self.sales_table.setItem(i, 1, QTableWidgetItem(sale['product_name']))
            self.sales_table.setItem(i, 2, QTableWidgetItem(str(sale['quantity'])))
            self.sales_table.setItem(i, 3, QTableWidgetItem(f"{sale['price']}₽"))
            self.sales_table.setItem(i, 4, QTableWidgetItem(f"{sale['revenue']}₽"))
            self.sales_table.setItem(i, 5, QTableWidgetItem(str(sale['remaining'])))
        
        self.sales_table.resizeColumnsToContents()
    
    def export_to_excel(self):
        if not self.sales:
            QMessageBox.warning(self, "Ошибка", "Нет данных для экспорта")
            return
        
        # Предлагаем сохранить в папку данных
        default_filename = f"sales_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        default_path = os.path.join(DATA_DIR, default_filename)
        
        file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить файл", 
                                                   default_path,
                                                   "CSV файлы (*.csv)")
        
        if file_path:
            try:
                import csv
                with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Дата", "Товар", "Количество", "Цена за шт.", "Выручка", "Остаток"])
                    
                    for sale in self.sales:
                        writer.writerow([
                            sale['date'],
                            sale['product_name'],
                            sale['quantity'],
                            sale['price'],
                            sale['revenue'],
                            sale['remaining']
                        ])
                
                QMessageBox.information(self, "Успех", f"Данные экспортированы в {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл: {str(e)}")


class MainWindow(QMainWindow):
    """Главное окно приложения с темной темой"""
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle("Управление продажами - Система учета")
        self.setGeometry(100, 100, 1400, 850)
        
        # Устанавливаем темную тему для главного окна
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2d2d2d;
            }
            QLabel {
                font-size: 12px;
                font-weight: bold;
                color: #ffffff;
            }
            QMenuBar {
                background-color: #3a3a3a;
                color: #ffffff;
                font-weight: bold;
            }
            QMenuBar::item:selected {
                background-color: #ffd700;
                color: #000000;
                border-radius: 5px;
            }
            QMenu {
                background-color: #3a3a3a;
                color: #ffffff;
                border: 1px solid #ffd700;
                border-radius: 8px;
            }
            QMenu::item:selected {
                background-color: #ffd700;
                color: #000000;
            }
            QMessageBox {
                background-color: #2d2d2d;
                color: #ffffff;
            }
        """)
        
        # Создаем кастомные вкладки
        tabs = CustomTabWidget()
        
        # Вкладка 1: Калькулятор
        self.calculator_tab = CalculatorWidget()
        tabs.addTab(self.calculator_tab, "Калькулятор")
        
        # Вкладка 2: База данных товаров
        self.database_tab = DatabaseWidget()
        tabs.addTab(self.database_tab, "База товаров")
        
        # Вкладка 3: Продажи
        self.sales_tab = SalesWidget(self.database_tab)
        tabs.addTab(self.sales_tab, "Продажи")
        
        # Вкладка 4: Статистика
        self.stats_tab = QWidget()
        self.init_stats_tab()
        tabs.addTab(self.stats_tab, "Статистика")
        
        self.setCentralWidget(tabs)
        
        # Создаем строку меню
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")
        
        # Добавляем пункт "Открыть папку с данными"
        open_data_action = file_menu.addAction("📁 Открыть папку с данными")
        open_data_action.triggered.connect(self.open_data_folder)
        
        file_menu.addSeparator()
        
        exit_action = file_menu.addAction("Выход")
        exit_action.triggered.connect(self.close)
        
        help_menu = menubar.addMenu("Помощь")
        about_action = help_menu.addAction("О программе")
        about_action.triggered.connect(self.show_about)
    
    def open_data_folder(self):
        """Открывает папку с данными в проводнике"""
        import subprocess
        import platform
        
        if platform.system() == "Windows":
            os.startfile(DATA_DIR)
        elif platform.system() == "Darwin":  # macOS
            subprocess.run(["open", DATA_DIR])
        else:  # Linux
            subprocess.run(["xdg-open", DATA_DIR])
    
    def init_stats_tab(self):
        """Инициализирует вкладку статистики"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        stats_text = QTextEdit()
        stats_text.setReadOnly(True)
        stats_text.setStyleSheet("""
            QTextEdit {
                border: 2px solid #ffd700;
                border-radius: 15px;
                padding: 15px;
                font-size: 12px;
                background-color: #2d2d2d;
                color: #ffffff;
            }
        """)
        
        update_button = QPushButton("🔄 Обновить статистику")
        update_button.setMinimumHeight(45)
        update_button.setStyleSheet("""
            QPushButton {
                background-color: #ffd700;
                color: #000000;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #ffed4a;
            }
            QPushButton:pressed {
                background-color: #e6b800;
            }
        """)
        
        def update_stats():
            total_revenue = sum(sale['revenue'] for sale in self.sales_tab.sales)
            total_items = sum(sale['quantity'] for sale in self.sales_tab.sales)
            total_in_stock = sum(product['quantity'] for product in self.database_tab.products)
            avg_check = total_revenue / len(self.sales_tab.sales) if self.sales_tab.sales else 0
            
            product_sales = {}
            for sale in self.sales_tab.sales:
                product_sales[sale['product_name']] = product_sales.get(sale['product_name'], 0) + sale['quantity']
            
            popular = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)[:5]
            
            stats = f"""
            <div style="font-family: Arial; padding: 10px;">
                <h1 style="color: #ffd700; text-align: center;">📊 Статистика продаж</h1>
                
                <div style="background-color: #3a3a3a; border: 2px solid #ffd700; border-radius: 15px; padding: 15px; margin: 10px 0;">
                    <h2 style="color: #ffd700;">💰 Основные показатели:</h2>
                    <ul style="font-size: 14px; line-height: 1.6; color: #ffffff;">
                        <li><b>Общая выручка:</b> <span style="color: #28a745; font-size: 18px;">{total_revenue:,.2f} ₽</span></li>
                        <li><b>Всего продано товаров:</b> <span style="color: #17a2b8;">{total_items} шт.</span></li>
                        <li><b>Товаров на складе:</b> <span style="color: #ffc107;">{total_in_stock} шт.</span></li>
                        <li><b>Средний чек:</b> <span style="color: #fd7e14;">{avg_check:,.2f} ₽</span></li>
                        <li><b>Количество продаж:</b> <span style="color: #6f42c1;">{len(self.sales_tab.sales)}</span></li>
                    </ul>
                </div>
                
                <div style="background-color: #3a3a3a; border: 2px solid #28a745; border-radius: 15px; padding: 15px; margin: 10px 0;">
                    <h2 style="color: #28a745;">🏆 Топ-5 популярных товаров:</h2>
                    <ol style="font-size: 14px; line-height: 1.8; color: #ffffff;">
            """
            
            for product, quantity in popular:
                stats += f"<li><b>{product}</b> - {quantity} шт.</li>"
            
            stats += f"""
                    </ol>
                </div>
                
                <div style="background-color: #3a3a3a; border: 2px solid #17a2b8; border-radius: 15px; padding: 15px; margin: 10px 0;">
                    <h2 style="color: #17a2b8;">ℹ️ Информация о системе:</h2>
                    <ul style="font-size: 14px; line-height: 1.6; color: #ffffff;">
                        <li><b>Всего товаров в базе:</b> {len(self.database_tab.products)}</li>
                        <li><b>Файл БД:</b> products.json</li>
                        <li><b>Файл продаж:</b> sales.json</li>
                        <li><b>Папка с изображениями:</b> product_images/</li>
                        <li><b>Версия программы:</b> 2.0</li>
                    </ul>
                </div>
                
                <div style="background-color: #3a3a3a; border: 2px solid #17a2b8; border-radius: 15px; padding: 15px; margin: 10px 0;">
                    <h2 style="color: #17a2b8;">📁 Расположение данных:</h2>
                    <ul style="font-size: 14px; line-height: 1.6; color: #ffffff;">
                        <li><b>Папка данных:</b><br><code style="font-size: 11px;">{DATA_DIR}</code></li>
                        <li><b>Файл товаров:</b><br><code style="font-size: 11px;">{PRODUCTS_FILE}</code></li>
                        <li><b>Файл продаж:</b><br><code style="font-size: 11px;">{SALES_FILE}</code></li>
                        <li><b>Папка изображений:</b><br><code style="font-size: 11px;">{IMAGES_DIR}</code></li>
                    </ul>
                </div>
            </div>
            """
            
            stats_text.setHtml(stats)
        
        update_button.clicked.connect(update_stats)
        
        layout.addWidget(stats_text)
        layout.addWidget(update_button)
        
        self.stats_tab.setLayout(layout)
        update_stats()
    
    def show_about(self):
        QMessageBox.about(self, "О программе", 
                         "<h2 style='color:#ffd700;'>📱 Управление продажами</h2>"
                         "<p><b>Версия 1.1</b></p>"
                         "<p>Мощная система для учета продаж и товаров</p>"
                         "<br>"
                         "<h3>✨ Возможности:</h3>"
                         "<ul>"
                         "<li>📱 Встроенный калькулятор</li>"
                         "<li>📦 Управление базой товаров с фото</li>"
                         "<li>💰 Учет продаж</li>"
                         "<li>📊 Экспорт в Excel</li>"
                         "<li>📈 Статистика продаж</li>"
                         "<li>🖼️ Вставка изображений (Ctrl+V)</li>"
                         "<li>📁 Выбор файла изображения</li>"
                         "<li>🖱️ Drag & Drop изображений</li>"
                         "<li>📂 Все данные сохраняются в папку app_data/</li>"
                         "</ul>"
                         "<br>"
                         "<h3>📁 Расположение данных:</h3>"
                         f"<p><code>{DATA_DIR}</code></p>"
                         "<br>"
                         "<p>© 2024 Все права защищены</p>")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()