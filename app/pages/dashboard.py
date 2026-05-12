from PyQt6.QtWidgets import QComboBox, QLabel, QPushButton, QVBoxLayout, QWidget

from db import list_customers, list_files, list_followups, list_industries, list_notifications


class DashboardPage(QWidget):
    # Build the dashboard/analytics UI.
    def __init__(self) -> None:
        super().__init__()
        self.industry_combo = QComboBox()
        self.industry_combo.currentIndexChanged.connect(self._refresh_metrics)
        self.customers_label = QLabel()
        self.files_label = QLabel()
        self.notifications_label = QLabel()
        self.followups_label = QLabel()

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_metrics)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Dashboard & Analytics"))
        layout.addWidget(self.industry_combo)
        layout.addWidget(self.customers_label)
        layout.addWidget(self.files_label)
        layout.addWidget(self.notifications_label)
        layout.addWidget(self.followups_label)
        layout.addWidget(refresh_btn)
        layout.addStretch()

        self._load_industries()
        self._refresh_metrics()

    # Load industries for dashboard filtering.
    def _load_industries(self) -> None:
        self.industry_combo.clear()
        self.industry_combo.addItem("All industries", None)
        for industry_id, name in list_industries():
            self.industry_combo.addItem(name, industry_id)

    # Refresh dashboard metrics.
    def _refresh_metrics(self) -> None:
        industry_id = self.industry_combo.currentData()
        customers = list_customers()
        if industry_id:
            customer_ids = {c[0] for c in customers if c[5] == industry_id}
            customers_count = len(customer_ids)
            files_count = len([f for f in list_files() if f[5] in customer_ids])
            pending_notifications = len(
                [
                    n
                    for n in list_notifications()
                    if n[4] == "pending" and n[1] in customer_ids
                ]
            )
            open_followups = len(
                [f for f in list_followups("open") if f[1] in customer_ids]
            )
        else:
            customers_count = len(customers)
            files_count = len(list_files())
            pending_notifications = len(
                [n for n in list_notifications() if n[4] == "pending"]
            )
            open_followups = len(list_followups("open"))

        self.customers_label.setText(f"Total customers: {customers_count}")
        self.files_label.setText(f"Total files: {files_count}")
        self.notifications_label.setText(
            f"Pending reminders: {pending_notifications}"
        )
        self.followups_label.setText(f"Open follow-ups: {open_followups}")
