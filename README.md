# XTech CRM

[![Ask DeepWiki](https://devin.ai/assets/askdeepwiki.png)](https://deepwiki.com/mohamed90315/DemoCRM.git)

XTech CRM is a desktop Customer Relationship Management application built with Python and PyQt6. It provides a comprehensive suite of tools for managing customers, tracking interactions, and analyzing data to improve business relationships. The application uses a local SQLite database, ensuring all your data is stored securely on your machine.

## Key Features

*   **Customer Management**: Add, view, edit, and delete customer profiles. Organize customers by industry and status (lead, active, inactive).
*   **Dynamic Custom Fields**: Create and manage industry-specific fields to capture relevant customer information. Default schemas are provided for industries like Real Estate, Gyms, Clinics, and more.
*   **File Management**: Upload and associate documents, images, and other files with specific customer profiles.
*   **Activity Timeline**: Automatically logs key events for each customer, such as creation, updates, file uploads, and reminders, providing a complete interaction history.
*   **Notifications & Reminders**: Set up due-date-based reminders for follow-ups or important tasks, which can be linked to customers.
*   **Automated Lead Scoring**: A built-in service scores leads based on their status, engagement level, and associated activities to help prioritize sales efforts.
*   **Automated Follow-ups**: The system automatically generates follow-up tasks for high-scoring leads, ensuring timely engagement.
*   **Dashboard & Analytics**: A central dashboard provides at-a-glance metrics, including total customers, file counts, pending reminders, and open follow-ups, with filtering by industry.
*   **CSV Reporting**: Generate and export comprehensive customer reports in CSV format for external analysis or record-keeping.
*   **Local-First Data**: All CRM data is stored in a local SQLite database file, giving you full control and ownership of your information.

## Tech Stack

*   **Programming Language**: Python
*   **GUI Framework**: PyQt6
*   **Database**: SQLite

## Getting Started

Follow these instructions to get a copy of the project up and running on your local machine.

### Prerequisites

*   Python 3.x
*   pip (Python package installer)

### Installation

1.  **Clone the repository:**
    ```sh
    git clone https://github.com/mohamed90315/democrm.git
    cd democrm
    ```

2.  **Install the required dependencies:**
    ```sh
    pip install -r requirements.txt
    ```

3.  **Run the application:**
    ```sh
    python main.py
    ```

## Usage

1.  Upon launching the application for the first time, you will be presented with a login screen.
2.  Enter a phone number and your full name. If the phone number is not registered, a new user account will be created. The application does not currently implement OTP verification.
3.  Click "Login" to access the main CRM window.
4.  The main window features a navigation panel on the left to switch between different modules:
    *   **Dashboard**: View key performance indicators.
    *   **Customers**: Manage your customer database.
    *   **Files**: Upload and manage files associated with customers.
    *   **Notifications**: Create and track reminders.
    *   **Reports**: Generate and view data reports.
5.  Your user information and the path to the local database file (`crm.db`) are displayed in the status bar at the bottom. The database file is located in `~/AppData/Local/XTechCRM/`.

## Project Structure

The repository is organized as follows:

```
├── main.py                   # Main entry point for the application
├── db.py                     # Handles all SQLite database interactions and schema management
├── requirements.txt          # Lists Python package dependencies
└── app/
    ├── app_core.py           # Core application logic, initializes UI
    ├── login.py              # UI and logic for the login window
    ├── main_window.py        # Main application window with navigation and page stacking
    ├── pages/                # Contains UI widgets for each section of the CRM
    │   ├── customers.py      # Customer management page
    │   ├── dashboard.py      # Analytics and metrics dashboard
    │   ├── files.py          # File management and upload page
    │   ├── notifications.py  # Reminders and notifications page
    │   └── reports.py        # Report generation page
    └── services/
        └── lead_scoring.py   # Business logic for calculating and updating lead scores
