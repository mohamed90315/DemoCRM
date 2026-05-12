import csv
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from db import create_report, get_app_data_dir, list_customers, list_industries, list_reports


class ReportsPage(QWidget):
    # Build the automated reports UI.
    def __init__(self) -> None:
        super().__init__()
        self.reports_cache = {}

        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_report_selected)

        generate_btn = QPushButton("Generate Customers Report")
        generate_btn.clicked.connect(self._generate_report)

        open_btn = QPushButton("Open Report")
        open_btn.clicked.connect(self._open_report)

        right_layout = QVBoxLayout()
        right_layout.addWidget(generate_btn)
        right_layout.addWidget(open_btn)
        right_layout.addStretch()

        right_panel = QWidget()
        right_panel.setLayout(right_layout)

        splitter = QSplitter()
        splitter.addWidget(self.list_widget)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)

        self._refresh_reports()

    # Refresh the report list from the database.
    def _refresh_reports(self) -> None:
        self.list_widget.clear()
        self.reports_cache = {}
        for report_id, name, generated_at, file_path in list_reports():
            self.reports_cache[report_id] = (name, generated_at, file_path)
            item = QListWidgetItem(f"{name} - {generated_at}")
            item.setData(Qt.ItemDataRole.UserRole, report_id)
            self.list_widget.addItem(item)

    # Handle report selection.
    def _on_report_selected(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return

    # Generate a CSV customers report.
    def _generate_report(self) -> None:
        report_dir = get_app_data_dir() / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        report_name = f"Customers Report {timestamp}"
        report_path = report_dir / f"customers_report_{timestamp}.csv"

        industries = {iid: name for iid, name in list_industries()}
        with report_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["ID", "Name", "Phone", "Email", "Status", "Industry"])
            for row in list_customers():
                customer_id, name, phone, email, status, industry_id = row
                industry_name = industries.get(industry_id, "")
                writer.writerow(
                    [customer_id, name, phone or "", email or "", status, industry_name]
                )

        create_report(report_name, str(report_path))
        self._refresh_reports()

    # Open the selected report file.
    def _open_report(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "No selection", "Select a report first.")
            return
        report_id = item.data(Qt.ItemDataRole.UserRole)
        report = self.reports_cache.get(report_id)
        if not report:
            return
        _name, _generated_at, file_path = report
        if not file_path or not Path(file_path).exists():
            QMessageBox.warning(self, "Missing file", "Report file not found.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(file_path)))
