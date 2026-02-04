import sys
import mysql.connector
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'autoservice'
}

USERS = {
    'admin': {'password': 'admin123', 'role': 'admin'},
    'user1': {'password': 'user123', 'role': 'user'}
}


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Авторизация')
        self.setFixedSize(300, 200)

        layout = QVBoxLayout()

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText('Логин')
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('Пароль')
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        login_btn = QPushButton('Войти')
        login_btn.clicked.connect(self.check_login)

        layout.addWidget(QLabel('Автосервис - Вход'))
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(login_btn)

        self.setLayout(layout)

    def check_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        if username in USERS and USERS[username]['password'] == password:
            role = USERS[username]['role']
            self.main_window = MainWindow(role)
            self.main_window.show()
            self.close()
        else:
            QMessageBox.warning(self, 'Ошибка', 'Неверный логин или пароль')


class MainWindow(QMainWindow):
    def __init__(self, role):
        super().__init__()
        self.role = role
        self.connection = None
        self.current_table = "clients"
        self.initUI()
        self.connect_to_db()
        self.load_data()

    def connect_to_db(self):
        try:
            self.connection = mysql.connector.connect(**DB_CONFIG)
        except mysql.connector.Error as err:
            QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться к БД: {err}")

    def initUI(self):
        self.setWindowTitle(f'Автосервис - {"Админ" if self.role == "admin" else "Клиент"}')
        self.setGeometry(100, 100, 800, 500)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()

        table_combo = QComboBox()
        table_combo.addItems(["Клиенты", "Автомобили", "Заказы"])
        table_combo.currentTextChanged.connect(self.change_table)

        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск...")
        search_btn = QPushButton("Найти")
        search_btn.clicked.connect(self.search_data)

        if self.role == "admin":
            btn_layout = QHBoxLayout()
            add_btn = QPushButton("Добавить")
            edit_btn = QPushButton("Изменить")
            delete_btn = QPushButton("Удалить")

            add_btn.clicked.connect(self.add_record)
            edit_btn.clicked.connect(self.edit_record)
            delete_btn.clicked.connect(self.delete_record)

            btn_layout.addWidget(add_btn)
            btn_layout.addWidget(edit_btn)
            btn_layout.addWidget(delete_btn)
            layout.addLayout(btn_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Название", "Телефон", "Email", "Дата создания"])

        search_layout.addWidget(QLabel("Таблица:"))
        search_layout.addWidget(table_combo)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)

        layout.addLayout(search_layout)
        layout.addWidget(self.table)

        central_widget.setLayout(layout)

    def change_table(self, table_name):
        if table_name == "Клиенты":
            self.current_table = "clients"
            self.table.setHorizontalHeaderLabels(["ID", "Имя", "Телефон", "Email", "Дата создания"])
        elif table_name == "Автомобили":
            self.current_table = "cars"
            self.table.setHorizontalHeaderLabels(["ID", "Клиент ID", "Марка", "Модель", "Год"])
        else:
            self.current_table = "orders"
            self.table.setHorizontalHeaderLabels(["ID", "Авто ID", "Описание", "Стоимость", "Статус"])
        self.load_data()

    def load_data(self):
        if not self.connection:
            return

        try:
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT * FROM {self.current_table}")
            rows = cursor.fetchall()

            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    item = QTableWidgetItem(str(value) if value else "")
                    if self.role == "user":
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(i, j, item)

        except mysql.connector.Error as err:
            QMessageBox.warning(self, "Ошибка", f"Ошибка загрузки данных: {err}")

    def search_data(self):
        search_text = self.search_input.text()
        if not search_text:
            self.load_data()
            return

        try:
            cursor = self.connection.cursor()
            if self.current_table == "clients":
                query = "SELECT * FROM clients WHERE name LIKE %s OR phone LIKE %s OR email LIKE %s"
                cursor.execute(query, (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%"))
            elif self.current_table == "cars":
                query = "SELECT * FROM cars WHERE brand LIKE %s OR model LIKE %s"
                cursor.execute(query, (f"%{search_text}%", f"%{search_text}%"))
            else:
                query = "SELECT * FROM orders WHERE description LIKE %s"
                cursor.execute(query, (f"%{search_text}%",))

            rows = cursor.fetchall()
            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    self.table.setItem(i, j, QTableWidgetItem(str(value) if value else ""))

        except mysql.connector.Error as err:
            QMessageBox.warning(self, "Ошибка", f"Ошибка поиска: {err}")

    def add_record(self):
        if self.role != "admin":
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Добавить запись")
        layout = QVBoxLayout()

        name_input = QLineEdit()
        phone_input = QLineEdit()
        email_input = QLineEdit()

        layout.addWidget(QLabel("Имя:"))
        layout.addWidget(name_input)
        layout.addWidget(QLabel("Телефон:"))
        layout.addWidget(phone_input)
        layout.addWidget(QLabel("Email:"))
        layout.addWidget(email_input)

        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btn_box.accepted.connect(
            lambda: self.save_add_record(name_input.text(), phone_input.text(), email_input.text(), dialog))
        btn_box.rejected.connect(dialog.reject)

        layout.addWidget(btn_box)
        dialog.setLayout(layout)
        dialog.exec()

    def save_add_record(self, name, phone, email, dialog):
        try:
            cursor = self.connection.cursor()
            query = "INSERT INTO clients (name, phone, email) VALUES (%s, %s, %s)"
            cursor.execute(query, (name, phone, email))
            self.connection.commit()
            self.load_data()
            dialog.close()
        except mysql.connector.Error as err:
            QMessageBox.warning(self, "Ошибка", f"Ошибка добавления: {err}")

    def edit_record(self):
        if self.role != "admin":
            return

        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для редактирования")
            return

        try:
            record_id = self.table.item(selected, 0).text()
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT * FROM {self.current_table} WHERE id = %s", (record_id,))
            record = cursor.fetchone()

            dialog = QDialog(self)
            dialog.setWindowTitle("Изменить запись")
            layout = QVBoxLayout()

            name_input = QLineEdit(str(record[1]))
            phone_input = QLineEdit(str(record[2]) if record[2] else "")
            email_input = QLineEdit(str(record[3]) if len(record) > 3 and record[3] else "")

            layout.addWidget(QLabel("Имя:"))
            layout.addWidget(name_input)
            layout.addWidget(QLabel("Телефон:"))
            layout.addWidget(phone_input)
            layout.addWidget(QLabel("Email:"))
            layout.addWidget(email_input)

            btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            btn_box.accepted.connect(
                lambda: self.save_edit_record(record_id, name_input.text(), phone_input.text(), email_input.text(),
                                              dialog))
            btn_box.rejected.connect(dialog.reject)

            layout.addWidget(btn_box)
            dialog.setLayout(layout)
            dialog.exec()

        except mysql.connector.Error as err:
            QMessageBox.warning(self, "Ошибка", f"Ошибка редактирования: {err}")

    def save_edit_record(self, record_id, name, phone, email, dialog):
        try:
            cursor = self.connection.cursor()
            query = "UPDATE clients SET name = %s, phone = %s, email = %s WHERE id = %s"
            cursor.execute(query, (name, phone, email, record_id))
            self.connection.commit()
            self.load_data()
            dialog.close()
        except mysql.connector.Error as err:
            QMessageBox.warning(self, "Ошибка", f"Ошибка обновления: {err}")

    def delete_record(self):
        if self.role != "admin":
            return

        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для удаления")
            return

        reply = QMessageBox.question(self, "Подтверждение", "Удалить выбранную запись?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                record_id = self.table.item(selected, 0).text()
                cursor = self.connection.cursor()
                cursor.execute(f"DELETE FROM {self.current_table} WHERE id = %s", (record_id,))
                self.connection.commit()
                self.load_data()
            except mysql.connector.Error as err:
                QMessageBox.warning(self, "Ошибка", f"Ошибка удаления: {err}")


def main():
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()