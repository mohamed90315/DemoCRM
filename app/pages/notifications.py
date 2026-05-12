from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.services.lead_scoring import update_lead_score_for_customer
from db import (
    add_activity,
    add_behavior_event,
    create_notification,
    delete_notification,
    list_customers,
    list_notifications,
    update_notification,
)


class NotificationsPage(QWidget):
    # Build the notifications/reminders UI.
    def __init__(self) -> None:
        super().__init__()
        self.current_notification_id = None
        self.notifications_cache = {}

        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_notification_selected)

        self.title_input = QLineEdit()
        self.customer_combo = QComboBox()
        self.due_date_input = QDateEdit()
        self.due_date_input.setCalendarPopup(True)
        self.due_date_input.setDate(QDate.currentDate())

        self.status_combo = QComboBox()
        self.status_combo.addItems(["pending", "done", "snoozed"])

        new_btn = QPushButton("New")
        new_btn.clicked.connect(self._new_notification)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save_notification)

        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self._delete_notification)

        form = QFormLayout()
        form.addRow("Title:", self.title_input)
        form.addRow("Customer:", self.customer_combo)
        form.addRow("Due date:", self.due_date_input)
        form.addRow("Status:", self.status_combo)

        actions = QHBoxLayout()
        actions.addWidget(new_btn)
        actions.addWidget(save_btn)
        actions.addWidget(delete_btn)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addLayout(form)
        right_layout.addLayout(actions)
        right_layout.addStretch()

        splitter = QSplitter()
        splitter.addWidget(self.list_widget)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(1, 1)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)

        self._refresh_customers()
        self._refresh_notifications()

    # Reload customers for the dropdown.
    def _refresh_customers(self) -> None:
        self.customer_combo.clear()
        self.customer_combo.addItem("No customer", None)
        for customer_id, name, _phone, _email, _status, _industry_id in list_customers():
            self.customer_combo.addItem(name, customer_id)

    # Reload notifications list.
    def _refresh_notifications(self) -> None:
        self.list_widget.clear()
        self.notifications_cache = {}
        customer_names = {
            cid: name
            for cid, name, _phone, _email, _status, _industry_id in list_customers()
        }
        for row in list_notifications():
            (
                notification_id,
                customer_id,
                title,
                due_at,
                status,
                _created_at,
            ) = row
            self.notifications_cache[notification_id] = row
            customer_label = customer_names.get(customer_id, "No customer")
            due_label = due_at or "No due date"
            item = QListWidgetItem(f"{title} ({customer_label}) - {due_label} [{status}]")
            item.setData(Qt.ItemDataRole.UserRole, notification_id)
            self.list_widget.addItem(item)

    # Handle notification selection.
    def _on_notification_selected(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        notification_id = current.data(Qt.ItemDataRole.UserRole)
        row = self.notifications_cache.get(notification_id)
        if not row:
            return
        (
            _id,
            customer_id,
            title,
            due_at,
            status,
            _created_at,
        ) = row
        self.current_notification_id = notification_id
        self.title_input.setText(title or "")
        if customer_id is None:
            self.customer_combo.setCurrentIndex(0)
        else:
            index = self.customer_combo.findData(customer_id)
            if index >= 0:
                self.customer_combo.setCurrentIndex(index)
        if due_at:
            self.due_date_input.setDate(QDate.fromString(due_at, "yyyy-MM-dd"))
        self.status_combo.setCurrentText(status or "pending")

    # Start a new notification entry.
    def _new_notification(self) -> None:
        self.current_notification_id = None
        self.title_input.clear()
        self.customer_combo.setCurrentIndex(0)
        self.due_date_input.setDate(QDate.currentDate())
        self.status_combo.setCurrentText("pending")

    # Save the notification (create or update).
    def _save_notification(self) -> None:
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Missing title", "Title is required.")
            return
        customer_id = self.customer_combo.currentData()
        due_at = self.due_date_input.date().toString("yyyy-MM-dd")
        status = self.status_combo.currentText()

        if self.current_notification_id is None:
            notification_id = create_notification(customer_id, title, due_at, status)
            self.current_notification_id = notification_id
            if customer_id:
                add_activity(
                    customer_id, "reminder_created", f"Reminder '{title}' created"
                )
                add_behavior_event(customer_id, "reminder_created", title)
                update_lead_score_for_customer(customer_id)
        else:
            update_notification(
                self.current_notification_id, customer_id, title, due_at, status
            )
            if customer_id:
                add_activity(
                    customer_id, "reminder_updated", f"Reminder '{title}' updated"
                )
                update_lead_score_for_customer(customer_id)

        self._refresh_notifications()
        self._select_notification_in_list(self.current_notification_id)

    # Select a notification in the list by ID.
    def _select_notification_in_list(self, notification_id: int | None) -> None:
        if notification_id is None:
            return
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == notification_id:
                self.list_widget.setCurrentItem(item)
                break

    # Delete the selected notification.
    def _delete_notification(self) -> None:
        if self.current_notification_id is None:
            QMessageBox.warning(self, "No selection", "Select a notification first.")
            return
        confirm = QMessageBox.question(
            self,
            "Delete reminder",
            "Are you sure you want to delete this reminder?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        delete_notification(self.current_notification_id)
        self._refresh_notifications()
        self._new_notification()
