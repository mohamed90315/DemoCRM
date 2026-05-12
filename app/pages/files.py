import shutil
from pathlib import Path
from uuid import uuid4

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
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
    create_file,
    delete_file,
    get_app_data_dir,
    list_customers,
    list_files,
)


class FilesPage(QWidget):
    # Build the file upload UI.
    def __init__(self) -> None:
        super().__init__()
        self.files_cache = {}

        self.file_list = QListWidget()
        self.file_list.currentItemChanged.connect(self._on_file_selected)

        self.customer_combo = QComboBox()

        upload_btn = QPushButton("Upload File")
        upload_btn.clicked.connect(self._upload_file)

        open_btn = QPushButton("Open File")
        open_btn.clicked.connect(self._open_file)

        delete_btn = QPushButton("Delete File")
        delete_btn.clicked.connect(self._delete_file)

        left_layout = QVBoxLayout()
        left_layout.addWidget(self.file_list)

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Attach to Customer (optional):"))
        right_layout.addWidget(self.customer_combo)
        right_layout.addWidget(upload_btn)
        right_layout.addWidget(open_btn)
        right_layout.addWidget(delete_btn)
        right_layout.addStretch()

        right_panel = QWidget()
        right_panel.setLayout(right_layout)

        splitter = QSplitter()
        splitter.addWidget(self.file_list)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)

        self._refresh_customers()
        self._refresh_files()

    # Reload customers for the attachment dropdown.
    def _refresh_customers(self) -> None:
        self.customer_combo.clear()
        self.customer_combo.addItem("No customer", None)
        for customer_id, name, _phone, _email, _status, _industry_id in list_customers():
            self.customer_combo.addItem(name, customer_id)

    # Reload file list from the database.
    def _refresh_files(self) -> None:
        self.file_list.clear()
        self.files_cache = {}
        customer_names = {
            cid: name
            for cid, name, _phone, _email, _status, _industry_id in list_customers()
        }
        for row in list_files():
            file_id, file_name, file_path, file_type, uploaded_at, customer_id = row
            self.files_cache[file_id] = row
            customer_label = customer_names.get(customer_id, "No customer")
            display = f"{file_name} ({customer_label})"
            item = QListWidgetItem(display)
            item.setData(Qt.ItemDataRole.UserRole, file_id)
            self.file_list.addItem(item)

    # Handle file selection in the list.
    def _on_file_selected(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        file_id = current.data(Qt.ItemDataRole.UserRole)
        row = self.files_cache.get(file_id)
        if not row:
            return
        _id, _name, _path, _type, _uploaded_at, customer_id = row
        if customer_id is None:
            self.customer_combo.setCurrentIndex(0)
        else:
            index = self.customer_combo.findData(customer_id)
            if index >= 0:
                self.customer_combo.setCurrentIndex(index)

    # Upload a file and store it locally.
    def _upload_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select file",
            "",
            "PDFs and Images (*.pdf *.png *.jpg *.jpeg *.gif);;All Files (*)",
        )
        if not file_path:
            return

        source = Path(file_path)
        uploads_dir = get_app_data_dir() / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        new_name = f"{uuid4().hex}{source.suffix}"
        destination = uploads_dir / new_name
        shutil.copy2(source, destination)

        customer_id = self.customer_combo.currentData()
        create_file(
            customer_id,
            source.name,
            str(destination),
            source.suffix.lower().lstrip("."),
        )
        if customer_id:
            add_activity(customer_id, "file_uploaded", f"File {source.name} uploaded")
            add_behavior_event(customer_id, "file_uploaded", source.name)
            update_lead_score_for_customer(customer_id)
        self._refresh_files()

    # Open the selected file using the OS default handler.
    def _open_file(self) -> None:
        item = self.file_list.currentItem()
        if not item:
            QMessageBox.warning(self, "No selection", "Select a file first.")
            return
        file_id = item.data(Qt.ItemDataRole.UserRole)
        row = self.files_cache.get(file_id)
        if not row:
            return
        _id, _name, path, _type, _uploaded_at, _customer_id = row
        file_path = Path(path)
        if not file_path.exists():
            QMessageBox.warning(self, "Missing file", "File not found on disk.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(file_path)))

    # Delete the selected file record and local file.
    def _delete_file(self) -> None:
        item = self.file_list.currentItem()
        if not item:
            QMessageBox.warning(self, "No selection", "Select a file first.")
            return
        file_id = item.data(Qt.ItemDataRole.UserRole)
        row = self.files_cache.get(file_id)
        if not row:
            return
        _id, _name, path, _type, _uploaded_at, _customer_id = row
        confirm = QMessageBox.question(
            self,
            "Delete file",
            "Are you sure you want to delete this file?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        file_path = Path(path)
        if file_path.exists():
            file_path.unlink()
        delete_file(file_id)
        self._refresh_files()
