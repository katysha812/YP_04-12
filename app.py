import sys
import os
from datetime import datetime
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from sqlalchemy import create_engine, func, text
from sqlalchemy.orm import sessionmaker

from models import *

# Подключение к базе данных - используем схему 'УП'
DB_URI = "postgresql+psycopg2://postgres:1234@localhost:5432/postgres?options=-csearch_path=УП"
engine = create_engine(DB_URI)
Session = sessionmaker(bind=engine)
session = Session()

def рассчитать_количество_материала(id_типа_продукта: int, id_типа_материала: int, 
                                   количество_продукции: int, параметр1: float, 
                                   параметр2: float) -> int:
    """
    Рассчитывает количество материала, необходимого для производства продукции.
    
    Args:
        id_типа_продукта: ID типа продукта
        id_типа_материала: ID типа материала
        количество_продукции: Количество продукции для производства
        параметр1: Первый параметр продукции (вещественное положительное число)
        параметр2: Второй параметр продукции (вещественное положительное число)
        
    Returns:
        int: Количество необходимого материала с учетом брака или -1 при ошибке
    """
    try:
        # Проверка входных данных
        if (количество_продукции <= 0 or параметр1 <= 0 or параметр2 <= 0 or 
            id_типа_продукта <= 0 or id_типа_материала <= 0):
            return -1
        
        # Получаем данные из базы
        тип_продукта = session.query(ТипПродукта).get(id_типа_продукта)
        тип_материала = session.query(ТипМатериала).get(id_типа_материала)
        
        if not тип_продукта or not тип_материала:
            return -1
        
        # Расчет количества материала на одну единицу продукции
        материал_на_единицу = параметр1 * параметр2 * тип_продукта.коэффициент_типа
        
        # Расчет общего количества материала без учета брака
        материал_без_брака = материал_на_единицу * количество_продукции
        
        # Учет брака материала (увеличиваем на процент брака)
        # Делим на 100 чтобы преобразовать проценты в десятичную дробь
        процент_брака_десятичный = тип_материала.процент_брака / 100.0
        материал_с_браком = материал_без_брака * (1.0 + процент_брака_десятичный)
        
        # Округляем до целого в большую сторону (брак не может быть дробным)
        материал_итого = int(материал_с_браком)
        if материал_с_браком > материал_итого:
            материал_итого += 1
        
        return материал_итого
        
    except Exception as e:
        print(f"Ошибка расчета материала: {e}")
        return -1

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Управление партнерами компании")
        self.setGeometry(100, 100, 1000, 700)
        self.setStyleSheet("background-color: #F4E8D3;")
        self.selected_partner_id = None
        self.init_ui()
        self.load_partners()
    
    def init_ui(self):
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Основной вертикальный layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Заголовок с логотипом
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: white;")
        header_widget.setFixedHeight(100)
        
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(20, 0, 20, 0)
        
        # Логотип
        logo_label = QLabel()
        logo_pixmap = QPixmap("logo.png")
        if not logo_pixmap.isNull():
            logo_label.setPixmap(logo_pixmap.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            logo_label.setText("🏢")
            logo_label.setStyleSheet("font-size: 24px; color: #67BA80;")
        
        # Название компании
        title_label = QLabel("Управление партнерами компании")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #333;
                margin-left: 15px;
            }
        """)
        
        header_layout.addWidget(logo_label)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        main_layout.addWidget(header_widget)
        
        # Панель кнопок
        button_panel = QWidget()
        button_panel.setStyleSheet("background-color: white; border-bottom: 1px solid #ddd;")
        button_panel.setFixedHeight(70)
        
        button_layout = QHBoxLayout(button_panel)
        button_layout.setContentsMargins(20, 15, 20, 15)
        
        # Кнопки (Добавить и Редактировать справа)
        btn_stylesheet = """
            QPushButton {
                font-size: 14px;
                padding: 10px 25px;
                border-radius: 4px;
                border: 1px solid #67BA80;
                background-color: white;
                color: #333;
                min-width: 130px;
            }
            QPushButton:hover {
                background-color: #F4E8D3;
            }
            QPushButton:pressed {
                background-color: #E8DCC3;
            }
            QPushButton:disabled {
                border-color: #ccc;
                color: #999;
            }
        """
        
        self.btn_history = QPushButton("История продаж")
        self.btn_history.setStyleSheet("""
            QPushButton {
                font-size: 14px;
                padding: 10px 25px;
                border-radius: 4px;
                border: none;
                background-color: #67BA80;
                color: white;
                min-width: 130px;
            }
            QPushButton:hover {
                background-color: #5AA870;
            }
            QPushButton:pressed {
                background-color: #4D9660;
            }
            QPushButton:disabled {
                background-color: #ccc;
                color: #666;
            }
        """)
        
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Редактировать")
        self.btn_material_calc = QPushButton("Расчет материала")
        
        for btn in [self.btn_add, self.btn_edit, self.btn_material_calc]:
            btn.setStyleSheet(btn_stylesheet)
            btn.setFixedHeight(40)
        
        self.btn_add.clicked.connect(self.add_partner)
        self.btn_edit.clicked.connect(self.edit_partner)
        self.btn_history.clicked.connect(self.show_sales_history)
        self.btn_material_calc.clicked.connect(self.show_material_calculator)
        
        self.btn_edit.setEnabled(False)
        self.btn_history.setEnabled(False)
        
        # Кнопки справа
        button_layout.addStretch()
        button_layout.addWidget(self.btn_add)
        button_layout.addWidget(self.btn_edit)
        button_layout.addWidget(self.btn_history)
        button_layout.addWidget(self.btn_material_calc)
        
        main_layout.addWidget(button_panel)
        
        # Область для карточек (ScrollArea)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: white;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: #f0f0f0;
                width: 10px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #67BA80;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        
        # Виджет для карточек
        self.cards_widget = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_widget)
        self.cards_layout.setContentsMargins(20, 20, 20, 20)
        self.cards_layout.setSpacing(15)
        self.cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.scroll_area.setWidget(self.cards_widget)
        main_layout.addWidget(self.scroll_area)
    
    def load_partners(self):
        """Загрузка и отображение карточек партнеров"""
        # Очистка старых карточек
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        try:
            partners = session.query(Партнеры).order_by(Партнеры.id).all()
            
            if not partners:
                no_data_label = QLabel("Нет данных о партнерах")
                no_data_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_data_label.setStyleSheet("font-size: 16px; color: #666; padding: 50px;")
                self.cards_layout.addWidget(no_data_label)
                return
            
            # Создание карточек партнеров
            for partner in partners:
                # Расчет общей суммы продаж для скидки
                total_sales = session.query(func.sum(Заявки.сумма)).filter(
                    Заявки.id_партнера == partner.id
                ).scalar() or 0
                
                card = self.create_partner_card(partner, total_sales)
                self.cards_layout.addWidget(card)
            
            # Растягивающийся элемент в конце
            self.cards_layout.addStretch()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки данных: {str(e)}")
    
    def create_partner_card(self, partner, total_sales):
        """Создание карточки партнера"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 20px;
            }
            QFrame:hover {
                border-color: #67BA80;
            }
        """)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(12)
        
        # Верхняя строка: тип, наименование и скидка справа
        top_layout = QHBoxLayout()
        
        # Левая часть: тип и наименование
        left_top_layout = QHBoxLayout()
        
        type_label = QLabel(partner.тип_партнера)
        type_label.setStyleSheet("""
            QLabel {
                background-color: #67BA80;
                color: white;
                padding: 4px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 13px;
            }
        """)
        
        name_label = QLabel(partner.наименование)
        name_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #333; margin-left: 10px;")
        
        left_top_layout.addWidget(type_label)
        left_top_layout.addWidget(name_label)
        left_top_layout.addStretch()
        
        # Правая часть: скидка
        discount = self.calculate_discount(total_sales)
        discount_label = QLabel(discount)
        discount_label.setStyleSheet("""
            QLabel {
                color: #67BA80;
                font-weight: bold;
                font-size: 16px;
            }
        """)
        
        top_layout.addLayout(left_top_layout)
        top_layout.addWidget(discount_label)
        
        layout.addLayout(top_layout)
        
        # Директор в одной строке
        director_layout = QHBoxLayout()
        director_label = QLabel("Директор:")
        director_label.setStyleSheet("font-size: 14px; color: #666;")
        
        director_value = QLabel(partner.директор)
        director_value.setStyleSheet("font-size: 14px; color: #333; font-weight: bold; margin-left: 5px;")
        
        director_layout.addWidget(director_label)
        director_layout.addWidget(director_value)
        director_layout.addStretch()
        
        # Телефон в одной строке
        phone_layout = QHBoxLayout()
        phone_label = QLabel("Телефон:")
        phone_label.setStyleSheet("font-size: 14px; color: #666;")
        
        phone_value = QLabel(partner.телефон)
        phone_value.setStyleSheet("font-size: 14px; color: #333; margin-left: 5px;")
        
        phone_layout.addWidget(phone_label)
        phone_layout.addWidget(phone_value)
        phone_layout.addStretch()
        
        # Нижняя строка: рейтинг слева
        bottom_layout = QHBoxLayout()
        
        # Рейтинг - просто текст без рамки
        rating_widget = QWidget()
        rating_widget.setStyleSheet("background-color: white;")
        rating_layout = QHBoxLayout(rating_widget)
        rating_layout.setContentsMargins(0, 0, 0, 0)
        
        rating_text = QLabel("Рейтинг:")
        rating_text.setStyleSheet("font-size: 14px; color: #666;")
        
        rating_value = QLabel(str(partner.рейтинг))
        rating_value.setStyleSheet("font-size: 14px; font-weight: bold; color: #333;")
        
        rating_layout.addWidget(rating_text)
        rating_layout.addWidget(rating_value)
        rating_layout.addStretch()
        
        bottom_layout.addWidget(rating_widget)
        bottom_layout.addStretch()
        
        # Добавление всех виджетов
        layout.addLayout(director_layout)
        layout.addLayout(phone_layout)
        layout.addLayout(bottom_layout)
        
        # Сохраняем ID партнера
        card.partner_id = partner.id
        
        # Обработчик клика
        card.mousePressEvent = lambda e, pid=partner.id: self.on_partner_selected(pid)
        
        return card
    
    def calculate_discount(self, total_sales):
        """Простой расчет скидки по объему продаж"""
        if total_sales < 10000:
            return "0%"
        elif total_sales < 50000:
            return "5%"
        elif total_sales < 300000:
            return "10%"
        else:
            return "15%"
    
    def on_partner_selected(self, partner_id):
        """Обработчик выбора партнера"""
        self.selected_partner_id = partner_id
        self.btn_edit.setEnabled(True)
        self.btn_history.setEnabled(True)
    
    def add_partner(self):
        """Диалог добавления партнера"""
        dialog = PartnerDialog()
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                # Создание нового партнера
                partner = Партнеры(
                    тип_партнера=dialog.type_combo.currentText(),
                    наименование=dialog.name_edit.text().strip(),
                    директор=dialog.director_edit.text().strip(),
                    телефон=dialog.phone_edit.text().strip(),
                    email=dialog.email_edit.text().strip(),
                    адрес=dialog.address_edit.text().strip(),
                    ИНН=dialog.inn_edit.text().strip(),
                    рейтинг=dialog.rating_spin.value()
                )
                
                session.add(partner)
                session.commit()
                
                self.load_partners()
                QMessageBox.information(self, "Успех", "Партнер успешно добавлен!")
                
            except Exception as e:
                session.rollback()
                
                # Если ошибка связана с последовательностью, пытаемся исправить
                if "повторяющееся значение ключа" in str(e):
                    try:
                        # Исправляем последовательность с использованием text()
                        session.execute(text("SELECT setval(pg_get_serial_sequence('\"УП\".\"партнеры\"', 'id'), coalesce(max(id), 0)+1, false) FROM \"УП\".\"партнеры\""))
                        session.commit()
                        
                        # Пытаемся снова добавить партнера
                        session.add(partner)
                        session.commit()
                        
                        self.load_partners()
                        QMessageBox.information(self, "Успех", "Партнер успешно добавлен!")
                    except Exception as e2:
                        session.rollback()
                        QMessageBox.critical(self, "Ошибка", f"Не удалось добавить партнера после исправления последовательности: {str(e2)}")
                else:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось добавить партнера: {str(e)}")
    
    def edit_partner(self):
        """Редактирование выбранного партнера"""
        if not self.selected_partner_id:
            QMessageBox.warning(self, "Внимание", "Выберите партнера для редактирования!")
            return
        
        try:
            partner = session.query(Партнеры).get(self.selected_partner_id)
            if not partner:
                QMessageBox.warning(self, "Ошибка", "Партнер не найден!")
                return
            
            dialog = PartnerDialog(partner)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                partner.тип_партнера = dialog.type_combo.currentText()
                partner.наименование = dialog.name_edit.text().strip()
                partner.директор = dialog.director_edit.text().strip()
                partner.телефон = dialog.phone_edit.text().strip()
                partner.email = dialog.email_edit.text().strip()
                partner.адрес = dialog.address_edit.text().strip()
                partner.ИНН = dialog.inn_edit.text().strip()
                partner.рейтинг = dialog.rating_spin.value()
                
                session.commit()
                self.load_partners()
                QMessageBox.information(self, "Успех", "Данные партнера обновлены!")
                
        except Exception as e:
            session.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка обновления: {str(e)}")
    
    def show_sales_history(self):
        """Показ истории продаж"""
        if not self.selected_partner_id:
            QMessageBox.warning(self, "Внимание", "Выберите партнера для просмотра истории!")
            return
        
        dialog = SalesHistoryDialog(self.selected_partner_id)
        dialog.exec()
    
    def show_material_calculator(self):
        """Показывает диалог расчета материала"""
        dialog = РасчетМатериаловDialog()
        dialog.exec()

class PartnerDialog(QDialog):
    def __init__(self, partner=None):
        super().__init__()
        self.setWindowTitle("Добавить партнера" if not partner else "Редактировать партнера")
        self.setFixedSize(600, 600)
        
        # Стили окна добавления/редактирования
        self.setStyleSheet("""
            QDialog {
                background-color: #F4E8D3;
            }
            QLabel {
                color: #333;
                font-size: 13px;
            }
            QLineEdit, QComboBox, QSpinBox {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                color: #333;
            }
            QSpinBox {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                color: #333;
                min-height: 35px;
                min-width: 120px; 
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 25px;  
                height: 15px; 
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border-color: #67BA80;
            }
            QPushButton {
                font-size: 14px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)
        
        # Заголовок
        if partner:
            title_text = f"Редактирование: {partner.наименование}"
        else:
            title_text = "Добавить партнера"
        
        title = QLabel(title_text)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #67BA80; margin-bottom: 20px;")
        layout.addWidget(title)
        
        # Форма - вертикальный layout
        form_layout = QVBoxLayout()
        form_layout.setSpacing(15)
        
        # Тип партнера
        type_widget = QWidget()
        type_layout = QHBoxLayout(type_widget)
        type_layout.setContentsMargins(0, 0, 0, 0)
        
        type_label = QLabel("Тип партнера:")
        type_label.setFixedWidth(150)
        type_label.setStyleSheet("font-weight: bold; color: #555;")
        self.type_combo = QComboBox()
        self.type_combo.addItems(["ЗАО", "ООО", "ПАО", "ОАО", "ИП"])
        
        type_layout.addWidget(type_label)
        type_layout.addWidget(self.type_combo)
        form_layout.addWidget(type_widget)
        
        # Наименование партнера
        name_widget = QWidget()
        name_layout = QHBoxLayout(name_widget)
        name_layout.setContentsMargins(0, 0, 0, 0)
        
        name_label = QLabel("Наименование:")
        name_label.setFixedWidth(150)
        name_label.setStyleSheet("font-weight: bold; color: #555;")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Введите наименование")
        
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_edit)
        form_layout.addWidget(name_widget)
        
        # Директор
        director_widget = QWidget()
        director_layout = QHBoxLayout(director_widget)
        director_layout.setContentsMargins(0, 0, 0, 0)
        
        director_label = QLabel("Директор:")
        director_label.setFixedWidth(150)
        director_label.setStyleSheet("font-weight: bold; color: #555;")
        self.director_edit = QLineEdit()
        self.director_edit.setPlaceholderText("Введите ФИО директора")
        
        director_layout.addWidget(director_label)
        director_layout.addWidget(self.director_edit)
        form_layout.addWidget(director_widget)
        
        # Телефон
        phone_widget = QWidget()
        phone_layout = QHBoxLayout(phone_widget)
        phone_layout.setContentsMargins(0, 0, 0, 0)
        
        phone_label = QLabel("Телефон:")
        phone_label.setFixedWidth(150)
        phone_label.setStyleSheet("font-weight: bold; color: #555;")
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("499 123 45 67")
        
        phone_layout.addWidget(phone_label)
        phone_layout.addWidget(self.phone_edit)
        form_layout.addWidget(phone_widget)
        
        # Email
        email_widget = QWidget()
        email_layout = QHBoxLayout(email_widget)
        email_layout.setContentsMargins(0, 0, 0, 0)
        
        email_label = QLabel("Email:")
        email_label.setFixedWidth(150)
        email_label.setStyleSheet("font-weight: bold; color: #555;")
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("email@example.com")
        
        email_layout.addWidget(email_label)
        email_layout.addWidget(self.email_edit)
        form_layout.addWidget(email_widget)
        
        # Адрес
        address_widget = QWidget()
        address_layout = QHBoxLayout(address_widget)
        address_layout.setContentsMargins(0, 0, 0, 0)
        
        address_label = QLabel("Адрес:")
        address_label.setFixedWidth(150)
        address_label.setStyleSheet("font-weight: bold; color: #555;")
        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText("Введите адрес")
        
        address_layout.addWidget(address_label)
        address_layout.addWidget(self.address_edit)
        form_layout.addWidget(address_widget)
        
        # ИНН
        inn_widget = QWidget()
        inn_layout = QHBoxLayout(inn_widget)
        inn_layout.setContentsMargins(0, 0, 0, 0)
        
        inn_label = QLabel("ИНН:")
        inn_label.setFixedWidth(150)
        inn_label.setStyleSheet("font-weight: bold; color: #555;")
        self.inn_edit = QLineEdit()
        self.inn_edit.setPlaceholderText("10 цифр")
        self.inn_edit.setMaxLength(10)
        
        inn_layout.addWidget(inn_label)
        inn_layout.addWidget(self.inn_edit)
        form_layout.addWidget(inn_widget)
        
        # Рейтинг
        rating_widget = QWidget()
        rating_layout = QHBoxLayout(rating_widget)
        rating_layout.setContentsMargins(0, 0, 0, 0)
        
        rating_label = QLabel("Рейтинг:")
        rating_label.setFixedWidth(150)
        rating_label.setStyleSheet("font-weight: bold; color: #555;")
        self.rating_spin = QSpinBox()
        self.rating_spin.setRange(0, 10)
        
        rating_layout.addWidget(rating_label)
        rating_layout.addWidget(self.rating_spin)
        form_layout.addWidget(rating_widget)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)
        
        self.btn_save = QPushButton("Сохранить")
        self.btn_save.setFixedHeight(40)
        self.btn_save.setStyleSheet("""
            QPushButton {
                padding: 0px 30px;
                border-radius: 6px;
                border: none;
                background-color: #67BA80;
                color: white;
                font-weight: bold;
                font-size: 14px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #5AA870;
            }
            QPushButton:pressed {
                background-color: #4D9660;
            }
        """)
        
        self.btn_cancel = QPushButton("Отменить")
        self.btn_cancel.setFixedHeight(40)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                padding: 0px 30px;
                border-radius: 6px;
                border: 2px solid #ddd;
                background-color: white;
                color: #333;
                font-weight: bold;
                font-size: 14px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #F4E8D3;
                border-color: #67BA80;
            }
            QPushButton:pressed {
                background-color: #E8DCC3;
            }
        """)
        
        self.btn_save.clicked.connect(self.validate_and_accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.btn_save)
        buttons_layout.addWidget(self.btn_cancel)
        buttons_layout.addStretch()
        
        layout.addLayout(buttons_layout)
        
        # Если редактирование - заполняем поля
        if partner:
            self.type_combo.setCurrentText(partner.тип_партнера)
            self.name_edit.setText(partner.наименование)
            self.director_edit.setText(partner.директор)
            self.phone_edit.setText(partner.телефон)
            self.email_edit.setText(partner.email)
            self.address_edit.setText(partner.адрес)
            self.inn_edit.setText(partner.ИНН)
            self.rating_spin.setValue(partner.рейтинг)
    
    def validate_and_accept(self):
        """Валидация и сохранение"""
        errors = []
        
        if not self.name_edit.text().strip():
            errors.append("Не указано наименование партнера")
        if not self.director_edit.text().strip():
            errors.append("Не указан директор")
        if not self.phone_edit.text().strip():
            errors.append("Не указан телефон")
        if not self.inn_edit.text().strip():
            errors.append("Не указан ИНН")
        elif not self.inn_edit.text().strip().isdigit() or len(self.inn_edit.text().strip()) != 10:
            errors.append("ИНН должен состоять из 10 цифр")
        
        if errors:
            QMessageBox.warning(self, "Ошибка валидации", "\n".join(errors))
            return
        
        self.accept()

class РасчетМатериаловDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Расчет необходимого материала")
        self.setFixedSize(600, 600)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #F4E8D3;
            }
            QLabel {
                color: #333333;
                font-size: 13px;
            }
            QSpinBox {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                color: #333;
                min-height: 15px;
                min-width: 120px; 
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 25px;  
                height: 15px; 
            }
            QLineEdit, QComboBox, QSpinBox{
                padding: 8px;
                border: 1px solid #cccccc;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                color: #000000;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus{
                border-color: #67BA80;
            }
            QPushButton {
                font-size: 14px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)
        
        # Заголовок
        title = QLabel("Расчет необходимого материала для производства")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #67BA80;")
        layout.addWidget(title)
        
        # Форма
        form_layout = QVBoxLayout()
        form_layout.setSpacing(12)
        
        # Загружаем доступные типы продукции и материалы
        типы_продукции = session.query(ТипПродукта).all()
        типы_материалов = session.query(ТипМатериала).all()
        
        # Тип продукции
        type_prod_layout = QHBoxLayout()
        type_prod_label = QLabel("Тип продукции:")
        type_prod_label.setFixedWidth(150)
        type_prod_label.setStyleSheet("font-weight: bold; color: #555;")
        
        self.type_prod_combo = QComboBox()
        for тип in типы_продукции:
            self.type_prod_combo.addItem(тип.название_типа, тип.id)
        
        type_prod_layout.addWidget(type_prod_label)
        type_prod_layout.addWidget(self.type_prod_combo)
        form_layout.addLayout(type_prod_layout)
        
        # Тип материала
        type_mat_layout = QHBoxLayout()
        type_mat_label = QLabel("Тип материала:")
        type_mat_label.setFixedWidth(150)
        type_mat_label.setStyleSheet("font-weight: bold; color: #555;")
        
        self.type_mat_combo = QComboBox()
        for тип in типы_материалов:
            self.type_mat_combo.addItem(тип.название_типа, тип.id)
        
        type_mat_layout.addWidget(type_mat_label)
        type_mat_layout.addWidget(self.type_mat_combo)
        form_layout.addLayout(type_mat_layout)
        
        # Количество продукции
        qty_layout = QHBoxLayout()
        qty_label = QLabel("Количество продукции:")
        qty_label.setFixedWidth(150)
        qty_label.setStyleSheet("font-weight: bold; color: #555;")
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, 10000)
        self.qty_spin.setValue(100)
        qty_layout.addWidget(qty_label)
        qty_layout.addWidget(self.qty_spin)
        form_layout.addLayout(qty_layout)
        
        # Параметр 1
        param1_layout = QHBoxLayout()
        param1_label = QLabel("Параметр продукции 1:")
        param1_label.setFixedWidth(150)
        param1_label.setStyleSheet("font-weight: bold; color: #555;")
        self.param1_edit = QLineEdit()
        self.param1_edit.setText("1.0")
        self.param1_edit.setPlaceholderText("Вещественное число")
        param1_layout.addWidget(param1_label)
        param1_layout.addWidget(self.param1_edit)
        form_layout.addLayout(param1_layout)
        
        # Параметр 2
        param2_layout = QHBoxLayout()
        param2_label = QLabel("Параметр продукции 2:")
        param2_label.setFixedWidth(150)
        param2_label.setStyleSheet("font-weight: bold; color: #555;")
        self.param2_edit = QLineEdit()
        self.param2_edit.setText("1.0")
        self.param2_edit.setPlaceholderText("Вещественное число")
        param2_layout.addWidget(param2_label)
        param2_layout.addWidget(self.param2_edit)
        form_layout.addLayout(param2_layout)
        
        layout.addLayout(form_layout)
        
        # Результат
        result_widget = QWidget()
        result_layout = QVBoxLayout(result_widget)
        result_layout.setContentsMargins(10, 15, 10, 10)
        
        self.result_label = QLabel("Результат расчета будет отображен здесь")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #333;
                background-color: white;
                padding: 10px;
                border-radius: 4px;
                border: 1px solid #ccc;
                min-height: 50px;
            }
        """)
        
        result_layout.addWidget(self.result_label)
        layout.addWidget(result_widget)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(15)
        
        self.btn_calculate = QPushButton("Рассчитать")
        self.btn_calculate.setFixedHeight(40)
        self.btn_calculate.setStyleSheet("""
            QPushButton {
                padding: 0px 30px;
                border-radius: 6px;
                border: none;
                background-color: #67BA80;
                color: white;
                font-weight: bold;
                font-size: 14px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #5AA870;
            }
        """)
        self.btn_calculate.clicked.connect(self.calculate_material)
        
        self.btn_close = QPushButton("Закрыть")
        self.btn_close.setFixedHeight(40)
        self.btn_close.setStyleSheet("""
            QPushButton {
                padding: 0px 30px;
                border-radius: 6px;
                border: 2px solid #ddd;
                background-color: white;
                color: #333;
                font-weight: bold;
                font-size: 14px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #F4E8D3;
                border-color: #67BA80;
            }
        """)
        self.btn_close.clicked.connect(self.close)
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.btn_calculate)
        buttons_layout.addWidget(self.btn_close)
        buttons_layout.addStretch()
        
        layout.addLayout(buttons_layout)
    
    def calculate_material(self):
        """Выполняет расчет материала"""
        try:
            # Получаем ID из выбранных элементов
            id_типа_продукта = self.type_prod_combo.currentData()
            id_типа_материала = self.type_mat_combo.currentData()
            
            if id_типа_продукта is None or id_типа_материала is None:
                self.result_label.setText("Ошибка: выберите тип продукции и тип материала")
                self.result_label.setStyleSheet("color: red; font-weight: bold; background-color: white; padding: 10px;")
                return
            
            количество_продукции = self.qty_spin.value()
            
            try:
                параметр1 = float(self.param1_edit.text().replace(',', '.'))
                параметр2 = float(self.param2_edit.text().replace(',', '.'))
            except ValueError:
                self.result_label.setText("Ошибка: параметры должны быть числами")
                self.result_label.setStyleSheet("color: red; font-weight: bold; background-color: white; padding: 10px;")
                return
            
            # Вызываем метод расчета
            результат = рассчитать_количество_материала(
                id_типа_продукта, 
                id_типа_материала,
                количество_продукции,
                параметр1,
                параметр2
            )
            
            if результат == -1:
                self.result_label.setText("Ошибка расчета: проверьте входные данные")
                self.result_label.setStyleSheet("color: red; font-weight: bold; background-color: white; padding: 10px;")
            else:
                # Получаем названия для отображения
                тип_продукта = session.query(ТипПродукта).get(id_типа_продукта)
                тип_материала = session.query(ТипМатериала).get(id_типа_материала)
                
                результат_текст = (
                    f"Для производства {количество_продукции} единиц продукции:\n"
                    f"Тип продукции: {тип_продукта.название_типа}\n"
                    f"Тип материала: {тип_материала.название_типа}\n"
                    f"Необходимо материала: {результат} единиц"
                )
                self.result_label.setText(результат_текст)
                self.result_label.setStyleSheet("color: green; font-weight: bold; background-color: white; padding: 10px;")
                
        except Exception as e:
            self.result_label.setText(f"Ошибка: {str(e)}")
            self.result_label.setStyleSheet("color: red; font-weight: bold; background-color: white; padding: 10px;")

class SalesHistoryDialog(QDialog):
    def __init__(self, partner_id):
        super().__init__()
        self.partner_id = partner_id
        
        self.setWindowTitle("История реализации продукции")
        self.setFixedSize(750, 550)
        
        # Устанавливаем шрифт
        font = QFont()
        font.setFamily("Arial")
        self.setFont(font)
        
        self.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #333;
                font-family: Arial;
            }
            QTableWidget {
                background-color: white;
                border: none;
                gridline-color: #ddd;
                alternate-background-color: #f9f9f9;
                selection-background-color: #E8F5E9;
                selection-color: #333;
                font-size: 13px;
                font-family: Arial;
            }
            QHeaderView::section {
                background-color: #F4E8D3;
                color: #000000;
                padding: 12px 10px;
                border: none;
                font-weight: bold;
                font-size: 14px;
                font-family: Arial;
            }
            QTableWidget::item {
                padding: 10px;
                border-bottom: 1px solid #eee;
                color: #333;
                font-family: Arial;
            }
            QTableWidget::item:selected {
                background-color: #E8F5E9;
                color: #333;
            }
            QPushButton {
                font-family: Arial;
            }
            .stats-label {
                font-size: 14px;
                color: #555;
                padding: 5px;
            }
            .stats-value {
                font-size: 16px;
                font-weight: bold;
                color: #333;
                padding: 5px;
            }
            .discount-label {
                font-size: 16px;
                font-weight: bold;
                color: #67BA80;
                padding: 5px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Заголовок
        title_label = QLabel("История реализации продукции")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #67BA80;")
        layout.addWidget(title_label)
        
        partner = session.query(Партнеры).get(partner_id)
        subtitle_label = QLabel(f"История продаж: {partner.наименование}")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("font-size: 14px; color: #666; margin-bottom: 10px;")
        layout.addWidget(subtitle_label)
        
        # Статистика продаж
        stats_widget = QWidget()
        stats_layout = QHBoxLayout(stats_widget)
        stats_layout.setContentsMargins(10, 10, 10, 10)
        
        # Общее количество
        total_qty_widget = QWidget()
        total_qty_layout = QVBoxLayout(total_qty_widget)
        total_qty_label = QLabel("Общее количество:")
        total_qty_label.setProperty("class", "stats-label")
        self.total_qty_value = QLabel("0")
        self.total_qty_value.setProperty("class", "stats-value")
        total_qty_layout.addWidget(total_qty_label)
        total_qty_layout.addWidget(self.total_qty_value)
        
        # Общая сумма
        total_amount_widget = QWidget()
        total_amount_layout = QVBoxLayout(total_amount_widget)
        total_amount_label = QLabel("Общая сумма продаж:")
        total_amount_label.setProperty("class", "stats-label")
        self.total_amount_value = QLabel("0 ₽")
        self.total_amount_value.setProperty("class", "stats-value")
        total_amount_layout.addWidget(total_amount_label)
        total_amount_layout.addWidget(self.total_amount_value)
        
        # Текущая скидка
        discount_widget = QWidget()
        discount_layout = QVBoxLayout(discount_widget)
        discount_label = QLabel("Текущая скидка:")
        discount_label.setProperty("class", "stats-label")
        self.discount_value = QLabel("0%")
        self.discount_value.setProperty("class", "discount-label")
        discount_layout.addWidget(discount_label)
        discount_layout.addWidget(self.discount_value)
        
        # Будущая скидка
        next_discount_widget = QWidget()
        next_discount_layout = QVBoxLayout(next_discount_widget)
        next_discount_label = QLabel("До повышения:")
        next_discount_label.setProperty("class", "stats-label")
        self.next_discount_value = QLabel("")
        self.next_discount_value.setProperty("class", "stats-value")
        next_discount_layout.addWidget(next_discount_label)
        next_discount_layout.addWidget(self.next_discount_value)
        
        stats_layout.addWidget(total_qty_widget)
        stats_layout.addWidget(total_amount_widget)
        stats_layout.addWidget(discount_widget)
        stats_layout.addWidget(next_discount_widget)
        stats_layout.addStretch()
        
        layout.addWidget(stats_widget)
        
        # Таблица
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Наименование продукции", "Количество", "Сумма", "Дата продажи"])
        
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(True)
        self.table.setGridStyle(Qt.PenStyle.SolidLine)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        
        self.load_sales_data()
        
        layout.addWidget(self.table)
        
        # Кнопка Назад
        btn_back = QPushButton("Назад")
        btn_back.setFixedSize(100, 40)
        btn_back.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: #333;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #67BA80; 
                color: white; 
                border-color: #67BA80;
            }
            QPushButton:pressed {
                background-color: #5AA870;  /* Темнее зеленый при нажатии */
                color: white;
            }
        """)
        btn_back.clicked.connect(self.close)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(btn_back)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
    
    def calculate_discount(self, total_sales):
        """Расчет скидки по объему продаж"""
        if total_sales < 10000:
            return 0, "0%", 10000
        elif total_sales < 50000:
            return 5, "5%", 50000
        elif total_sales < 300000:
            return 10, "10%", 300000
        else:
            return 15, "15%", None
    
    def load_sales_data(self):
        """Загрузка данных о продажах и расчет статистики"""
        try:
            # Получаем данные о продажах
            sales = session.query(Заявки, Продукция).join(
                Продукция, Заявки.артикул_продукции == Продукция.артикул
            ).filter(Заявки.id_партнера == self.partner_id).order_by(Заявки.дата_продажи.desc()).all()
            
            self.table.setRowCount(len(sales))
            
            total_quantity = 0
            total_amount = 0
            
            for row, (sale, product) in enumerate(sales):
                # Наименование продукции
                product_name = product.наименование
                
                item_name = QTableWidgetItem(product_name)
                item_name.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 0, item_name)
                
                # Количество
                item_qty = QTableWidgetItem(f"{sale.количество}")
                item_qty.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 1, item_qty)
                
                # Сумма
                item_amount = QTableWidgetItem(f"{sale.сумма:,.2f} ₽")
                item_amount.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 2, item_amount)
                
                # Дата продажи
                item_date = QTableWidgetItem(sale.дата_продажи.strftime("%d.%m.%Y"))
                item_date.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, 3, item_date)
                
                # Суммируем для статистики
                total_quantity += sale.количество
                total_amount += sale.сумма
            
            # Обновляем статистику
            self.total_qty_value.setText(f"{total_quantity}")
            self.total_amount_value.setText(f"{total_amount:,.2f} ₽")
            
            # Рассчитываем скидку
            discount_percent, discount_text, next_threshold = self.calculate_discount(total_amount)
            self.discount_value.setText(discount_text)
            
            # Рассчитываем следующий уровень скидки
            if next_threshold:
                amount_needed = next_threshold - total_amount
                if amount_needed > 0:
                    next_discount = "10%" if total_amount < 50000 else "15%"
                    self.next_discount_value.setText(f"Нужно {amount_needed:,.2f} ₽ для {next_discount}")
                else:
                    self.next_discount_value.setText("Достигнут максимальный уровень")
            else:
                self.next_discount_value.setText("15% (максимум)")
            
            # Если нет данных
            if not sales:
                self.table.setRowCount(1)
                item = QTableWidgetItem("Нет данных о продажах")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(0, 0, item)
                self.table.setSpan(0, 0, 1, 4)
                
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки данных: {str(e)}")

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # Устанавливаем шрифт по умолчанию для всего приложения
    font = QFont()
    font.setFamily("Arial")
    font.setPointSize(10)
    app.setFont(font)
    
    # Исправляем последовательность при старте 
    try:
        session.execute(text(
            "SELECT setval(pg_get_serial_sequence('\"УП\".\"партнеры\"', 'id'), "
            "coalesce(max(id), 0)+1, false) FROM \"УП\".\"партнеры\""
        ))
        session.commit()
        print("Последовательность исправлена")
    except Exception as e:
        print(f"Ошибка исправления последовательности: {e}")
        session.rollback()
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()