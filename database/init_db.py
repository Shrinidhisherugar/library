import sqlite3
import os
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

def init_db():
    db_path = os.path.join(os.path.dirname(__file__), 'library.db')
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')

    conn = sqlite3.connect(db_path)
    with open(schema_path, 'r') as f:
        conn.executescript(f.read())
    
    # Create default admin user
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (name, email, password_hash, is_admin) VALUES (?, ?, ?, ?)",
        ('Admin User', 'admin@library.com', generate_password_hash('admin123'), 1)
    )
    
    # Create default normal user
    cur.execute(
        "INSERT INTO users (name, email, password_hash, is_admin) VALUES (?, ?, ?, ?)",
        ('Test User', 'user@library.com', generate_password_hash('user123'), 0)
    )
    
    # Add some sample books
    books = [
        ('The Great Gatsby', 'F. Scott Fitzgerald', 'Fiction', '9780743273565', 5, 5),
        ('1984', 'George Orwell', 'Dystopian', '9780451524935', 3, 3),
        ('To Kill a Mockingbird', 'Harper Lee', 'Fiction', '9780060935467', 4, 4),
        ('A Brief History of Time', 'Stephen Hawking', 'Science', '9780553380163', 2, 2),
        ('The Catcher in the Rye', 'J.D. Salinger', 'Fiction', '9780316769488', 1, 1)
    ]
    cur.executemany(
        "INSERT INTO books (title, author, category, isbn, quantity, available) VALUES (?, ?, ?, ?, ?, ?)",
        books
    )
    
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()
