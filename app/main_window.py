from PyQt6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.pages.customers import CustomersPage
from app.pages.dashboard import DashboardPage
from app.pages.files import FilesPage
from app.pages.notifications import NotificationsPage
from app.pages.reports import ReportsPage
from db import get_db_path


class MainWindow(QMainWindow):
    # Initialize the main CRM window and base navigation.
    def __init__(self, user_name: str, user_phone: str) -> None:
        super().__init__()
        self.setWindowTitle("XTech CRM")
        self.resize(1100, 700)

        self.nav_list = QListWidget()
        self.nav_list.setMinimumWidth(220)
        self.pages = QStackedWidget()

        self._add_page("Dashboard", DashboardPage())
        self._add_page("Customers", CustomersPage())
        self._add_page("Files", FilesPage())
        self._add_page("Notifications", NotificationsPage())
        self._add_page("Reports", ReportsPage())
        self._add_page("Settings")

        self.nav_list.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav_list.setCurrentRow(0)

        splitter = QSplitter()
        splitter.addWidget(self.nav_list)
        splitter.addWidget(self.pages)
        splitter.setStretchFactor(1, 1)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(splitter)
        self.setCentralWidget(container)

        db_path = get_db_path()
        self.statusBar().showMessage(
            f"Logged in: {user_name} ({user_phone}) | Database: {db_path}"
        )

    # Add a page to the stacked widget and sidebar.
    def _add_page(self, title: str, widget: QWidget | None = None) -> None:
        if widget is None:
            widget = QWidget()
            layout = QVBoxLayout(widget)
            label = QLabel(f"{title} (coming next)")
            label.setStyleSheet("font-size: 18px;")
            layout.addWidget(label)
            layout.addStretch()

        self.pages.addWidget(widget)
        self.nav_list.addItem(QListWidgetItem(title))
