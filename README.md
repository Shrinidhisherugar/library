# Library Management System

A premium, modern web application built with Flask, SQLite, and vanilla HTML/CSS/JS.

## Features
- **User Authentication**: Secure login and registration.
- **Admin Dashboard**: Manage books (Add, Edit, Delete) and view all transactions across the library.
- **User Dashboard**: Browse available books, search functionality, borrow, and return books.
- **Dark Mode**: Integrated dark/light mode toggle that persists in `localStorage`.
- **Fines**: Automatic fine calculation ($10/day) for late returns past the 14-day due date.

## Setup Instructions

### 1. Requirements
Ensure you have Python 3 installed.
Install the dependencies:
```bash
pip install -r requirements.txt
```

### 2. Initialize Database
Run the setup script to create the SQLite database and populate it with sample data (and a default admin user):
```bash
python database/init_db.py
```

**Default Accounts:**
- Admin: `admin@library.com` / `admin123`
- User: `user@library.com` / `user123`

### 3. Run the Application
Start the Flask development server:
```bash
python backend/app.py
```

### 4. Access the Application
Open your web browser and navigate to:
`http://127.0.0.1:5000`
