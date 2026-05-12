from PyQt6.QtWidgets import (
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from db import create_session, create_user, get_user_by_phone, normalize_phone


# Simple phone-based login screen.
class LoginWindow(QWidget):
    # Build the login form UI.
    def __init__(self, on_login) -> None:
        super().__init__()
        self.on_login = on_login
        self.setWindowTitle("XTech CRM - Login")
        self.resize(420, 180)

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Phone number")

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Full name")

        self.otp_input = QLineEdit()
        self.otp_input.setPlaceholderText("OTP (coming soon)")
        self.otp_input.setEnabled(False)

        send_button = QPushButton("Send OTP (coming soon)")
        send_button.setEnabled(False)

        login_button = QPushButton("Login")
        login_button.clicked.connect(self._attempt_login)

        form = QFormLayout()
        form.addRow("Phone:", self.phone_input)
        form.addRow("Name:", self.name_input)
        form.addRow("OTP:", self.otp_input)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(send_button)
        layout.addWidget(login_button)

    # Validate login fields and open the main window.
    def _attempt_login(self) -> None:
        phone_raw = self.phone_input.text().strip()
        name = self.name_input.text().strip()

        if not phone_raw:
            QMessageBox.warning(self, "Missing phone", "Please enter a phone number.")
            return

        if not name:
            QMessageBox.warning(self, "Missing name", "Please enter your name.")
            return

        phone = normalize_phone(phone_raw)
        if not phone:
            QMessageBox.warning(
                self, "Invalid phone", "Phone number must include digits."
            )
            return

        user_row = get_user_by_phone(phone)
        if user_row is None:
            user_id = create_user(phone, name)
            user_name = name
            user_phone = phone
        else:
            user_id, user_phone, user_name = user_row
            if user_name and user_name != name:
                QMessageBox.warning(
                    self,
                    "Name mismatch",
                    "Name and phone cannot be changed. Please contact an admin.",
                )
                return
            user_name = user_name or name

        create_session(user_id)
        self.on_login(user_name, user_phone)
        self.close()
