from datetime import datetime, timedelta

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLineEdit,
    QLabel,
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
    create_custom_field,
    create_customer,
    create_followup,
    create_industry,
    delete_customer,
    get_customer_custom_field_values,
    has_open_followup,
    list_activity,
    list_custom_fields,
    list_customers,
    list_industries,
    update_customer,
)


class CustomersPage(QWidget):
    # Build the customer management UI.
    def __init__(self) -> None:
        super().__init__()
        self.current_customer_id = None
        self.customers_cache = {}
        self.custom_field_inputs = {}

        self.customer_list = QListWidget()
        self.customer_list.currentItemChanged.connect(self._on_customer_selected)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search customers...")
        self.search_input.textChanged.connect(self._refresh_customers)

        self.filter_industry_combo = QComboBox()
        self.filter_industry_combo.currentIndexChanged.connect(self._refresh_customers)

        self.filter_status_combo = QComboBox()
        self.filter_status_combo.addItems(["All", "active", "lead", "inactive"])
        self.filter_status_combo.currentIndexChanged.connect(self._refresh_customers)

        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.status_combo = QComboBox()
        self.status_combo.addItems(["active", "lead", "inactive"])

        self.industry_combo = QComboBox()
        self.industry_combo.currentIndexChanged.connect(self._on_industry_changed)

        self.lead_score_label = QLabel("Lead score: N/A")

        add_industry_btn = QPushButton("Add Industry")
        add_industry_btn.clicked.connect(self._add_industry)

        add_field_btn = QPushButton("Add Custom Field")
        add_field_btn.clicked.connect(self._add_custom_field)

        new_btn = QPushButton("New")
        new_btn.clicked.connect(self._new_customer)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save_customer)

        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self._delete_customer)

        form = QFormLayout()
        form.addRow("Name:", self.name_input)
        form.addRow("Phone:", self.phone_input)
        form.addRow("Email:", self.email_input)
        form.addRow("Status:", self.status_combo)
        form.addRow("Lead score:", self.lead_score_label)

        industry_row = QHBoxLayout()
        industry_row.addWidget(self.industry_combo)
        industry_row.addWidget(add_industry_btn)
        form.addRow("Industry:", industry_row)

        custom_fields_container = QWidget()
        self.custom_fields_layout = QFormLayout(custom_fields_container)

        activity_label = QLabel("Activity Timeline")
        self.activity_list = QListWidget()

        actions_row = QHBoxLayout()
        actions_row.addWidget(new_btn)
        actions_row.addWidget(save_btn)
        actions_row.addWidget(delete_btn)

        right_layout = QVBoxLayout()
        right_layout.addLayout(form)
        right_layout.addWidget(add_field_btn)
        right_layout.addWidget(custom_fields_container)
        right_layout.addWidget(activity_label)
        right_layout.addWidget(self.activity_list)
        right_layout.addLayout(actions_row)
        right_layout.addStretch()

        right_panel = QWidget()
        right_panel.setLayout(right_layout)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.search_input)
        left_layout.addWidget(self.filter_industry_combo)
        left_layout.addWidget(self.filter_status_combo)
        left_layout.addWidget(self.customer_list)

        splitter = QSplitter()
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(1, 1)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)

        self._load_industries()
        self._refresh_customers()

    # Reload industries into the combo box.
    def _load_industries(self) -> None:
        self.industry_combo.blockSignals(True)
        self.industry_combo.clear()
        industries = list_industries()
        for industry_id, name in industries:
            self.industry_combo.addItem(name, industry_id)
        self.industry_combo.blockSignals(False)
        if industries:
            self.industry_combo.setCurrentIndex(0)
            self._refresh_custom_fields()

        self.filter_industry_combo.blockSignals(True)
        self.filter_industry_combo.clear()
        self.filter_industry_combo.addItem("All industries", None)
        for industry_id, name in industries:
            self.filter_industry_combo.addItem(name, industry_id)
        self.filter_industry_combo.blockSignals(False)

    # Refresh custom fields for the selected industry.
    def _refresh_custom_fields(self) -> None:
        while self.custom_fields_layout.count():
            item = self.custom_fields_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.custom_field_inputs = {}

        industry_id = self._current_industry_id()
        if not industry_id:
            return

        for field_id, field_name, _field_type in list_custom_fields(industry_id):
            input_box = QLineEdit()
            self.custom_field_inputs[field_id] = input_box
            self.custom_fields_layout.addRow(f"{field_name}:", input_box)

    # Refresh the customer list from the database.
    def _refresh_customers(self) -> None:
        self.customer_list.clear()
        self.customers_cache = {}
        search_term = self.search_input.text().strip().lower()
        filter_industry_id = self.filter_industry_combo.currentData()
        filter_status = self.filter_status_combo.currentText()
        for row in list_customers():
            customer_id, name, phone, email, status, industry_id = row
            if filter_industry_id and industry_id != filter_industry_id:
                continue
            if filter_status != "All" and status != filter_status:
                continue
            if search_term:
                haystack = " ".join(
                    [
                        name or "",
                        phone or "",
                        email or "",
                    ]
                ).lower()
                if search_term not in haystack:
                    continue
            self.customers_cache[customer_id] = row
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, customer_id)
            self.customer_list.addItem(item)

    # Get current industry ID or None.
    def _current_industry_id(self) -> int | None:
        index = self.industry_combo.currentIndex()
        if index < 0:
            return None
        return int(self.industry_combo.currentData())

    # Handle industry selection change.
    def _on_industry_changed(self) -> None:
        self._refresh_custom_fields()
        if self.current_customer_id is None:
            self._clear_custom_field_values()

    # Handle customer selection from the list.
    def _on_customer_selected(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        customer_id = current.data(Qt.ItemDataRole.UserRole)
        add_behavior_event(customer_id, "customer_viewed", None)
        self._load_customer(customer_id)

    # Load customer data into the form.
    def _load_customer(self, customer_id: int) -> None:
        row = self.customers_cache.get(customer_id)
        if not row:
            return
        self.current_customer_id = customer_id
        _id, name, phone, email, status, industry_id = row
        self.name_input.setText(name or "")
        self.phone_input.setText(phone or "")
        self.email_input.setText(email or "")
        self.status_combo.setCurrentText(status or "active")

        if industry_id:
            index = self.industry_combo.findData(industry_id)
            if index >= 0:
                self.industry_combo.setCurrentIndex(index)
        self._refresh_custom_fields()
        self._apply_custom_field_values(customer_id)
        self._refresh_activity(customer_id)
        self._update_lead_score_display(customer_id)

    # Apply custom field values to the UI.
    def _apply_custom_field_values(self, customer_id: int) -> None:
        values = get_customer_custom_field_values(customer_id)
        for field_id, input_box in self.custom_field_inputs.items():
            input_box.setText(values.get(field_id, ""))

    # Clear custom field values in the UI.
    def _clear_custom_field_values(self) -> None:
        for input_box in self.custom_field_inputs.values():
            input_box.clear()

    # Add a new industry through a dialog.
    def _add_industry(self) -> None:
        name, ok = QInputDialog.getText(self, "Add Industry", "Industry name:")
        if not ok or not name.strip():
            return
        create_industry(name.strip())
        self._load_industries()

    # Add a custom field for the selected industry.
    def _add_custom_field(self) -> None:
        industry_id = self._current_industry_id()
        if not industry_id:
            QMessageBox.warning(self, "Missing industry", "Please select an industry.")
            return
        name, ok = QInputDialog.getText(self, "Add Custom Field", "Field name:")
        if not ok or not name.strip():
            return
        create_custom_field(industry_id, name.strip())
        self._refresh_custom_fields()

    # Clear form for a new customer entry.
    def _new_customer(self) -> None:
        self.current_customer_id = None
        self.name_input.clear()
        self.phone_input.clear()
        self.email_input.clear()
        self.status_combo.setCurrentText("active")
        self._refresh_custom_fields()
        self._clear_custom_field_values()
        self.activity_list.clear()
        self.lead_score_label.setText("Lead score: N/A")

    # Save the customer (create or update).
    def _save_customer(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing name", "Customer name is required.")
            return
        industry_id = self._current_industry_id()
        if not industry_id:
            QMessageBox.warning(self, "Missing industry", "Please select an industry.")
            return
        phone = self.phone_input.text().strip() or None
        email = self.email_input.text().strip() or None
        status = self.status_combo.currentText()
        custom_values = {
            field_id: input_box.text().strip()
            for field_id, input_box in self.custom_field_inputs.items()
        }

        if self.current_customer_id is None:
            customer_id = create_customer(
                industry_id, name, phone, email, status, custom_values
            )
            self.current_customer_id = customer_id
            add_activity(customer_id, "customer_created", f"Customer {name} created")
        else:
            update_customer(
                self.current_customer_id,
                industry_id,
                name,
                phone,
                email,
                status,
                custom_values,
            )
            add_activity(
                self.current_customer_id,
                "customer_updated",
                f"Customer {name} updated",
            )

        self._refresh_customers()
        self._select_customer_in_list(self.current_customer_id)
        self._refresh_activity(self.current_customer_id)
        self._update_lead_score_display(self.current_customer_id)

    # Select a customer in the list by ID.
    def _select_customer_in_list(self, customer_id: int | None) -> None:
        if customer_id is None:
            return
        for i in range(self.customer_list.count()):
            item = self.customer_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == customer_id:
                self.customer_list.setCurrentItem(item)
                break

    # Delete the selected customer.
    def _delete_customer(self) -> None:
        if self.current_customer_id is None:
            QMessageBox.warning(self, "No selection", "Select a customer first.")
            return
        confirm = QMessageBox.question(
            self,
            "Delete customer",
            "Are you sure you want to delete this customer?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        delete_customer(self.current_customer_id)
        self.current_customer_id = None
        self._refresh_customers()
        self._new_customer()

    # Refresh the activity timeline list.
    def _refresh_activity(self, customer_id: int | None) -> None:
        self.activity_list.clear()
        if customer_id is None:
            return
        for _id, activity_type, details, created_at in list_activity(customer_id):
            details_text = f" - {details}" if details else ""
            self.activity_list.addItem(f"{created_at} | {activity_type}{details_text}")

    # Update lead score and auto-create follow-up if needed.
    def _update_lead_score_display(self, customer_id: int) -> None:
        score = update_lead_score_for_customer(customer_id)
        self.lead_score_label.setText(f"Lead score: {score}")

        if score >= 70 and not has_open_followup(customer_id):
            due_at = (datetime.utcnow() + timedelta(days=3)).strftime("%Y-%m-%d")
            create_followup(customer_id, "High score follow-up", due_at)
            add_activity(customer_id, "followup_created", "Auto follow-up created")
