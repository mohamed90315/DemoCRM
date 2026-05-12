import sys

from PyQt6.QtWidgets import QApplication

from app.login import LoginWindow
from app.main_window import MainWindow
from db import get_db_path, init_db


# Ensure the data directory exists and the database is ready.
def ensure_workspace() -> None:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    init_db()


# App entry point.
def run_app() -> None:
    ensure_workspace()
    app = QApplication(sys.argv)
    main_window_holder = {"window": None}

    # Launch the main window after successful login.
    def open_main(user_name: str, user_phone: str) -> None:
        window = MainWindow(user_name, user_phone)
        main_window_holder["window"] = window
        window.show()

    login = LoginWindow(open_main)
    login.show()
    sys.exit(app.exec())
