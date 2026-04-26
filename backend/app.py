import os
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.secret_key = 'super_secret_library_key'
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database', 'library.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Ensure the database exists
if not os.path.exists(DB_PATH):
    print("Warning: library.db not found. Run init_db.py first.")

# === FRONTEND ROUTES ===
@app.route('/')
def index():
    return send_from_directory('../templates', 'index.html')

@app.route('/user')
def user_dashboard():
    if 'user_id' not in session or session.get('is_admin'):
        return "Unauthorized", 401
    return send_from_directory('../templates', 'user.html')

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or not session.get('is_admin'):
        return "Unauthorized", 401
    return send_from_directory('../templates', 'admin.html')

# === AUTHENTICATION API ===
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')

    if not name or not email or not password:
        return jsonify({'error': 'Missing fields'}), 400

    hashed_pw = generate_password_hash(password)

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)", (name, email, hashed_pw))
        conn.commit()
        return jsonify({'message': 'Registration successful'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already exists'}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['name'] = user['name']
        session['is_admin'] = bool(user['is_admin'])
        return jsonify({
            'message': 'Login successful',
            'is_admin': bool(user['is_admin'])
        }), 200
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'}), 200

@app.route('/api/me', methods=['GET'])
def me():
    if 'user_id' in session:
        return jsonify({
            'user_id': session['user_id'],
            'name': session['name'],
            'is_admin': session['is_admin']
        }), 200
    return jsonify({'error': 'Not logged in'}), 401

# === BOOKS API ===
@app.route('/api/books', methods=['GET'])
def get_books():
    search = request.args.get('search', '')
    conn = get_db_connection()
    query = "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR category LIKE ?"
    like_search = f"%{search}%"
    books = conn.execute(query, (like_search, like_search, like_search)).fetchall()
    conn.close()
    return jsonify([dict(b) for b in books]), 200

@app.route('/api/books', methods=['POST'])
def add_book():
    if not session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO books (title, author, category, isbn, quantity, available) VALUES (?, ?, ?, ?, ?, ?)",
            (data['title'], data['author'], data['category'], data['isbn'], data['quantity'], data['quantity'])
        )
        conn.commit()
        return jsonify({'message': 'Book added successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'ISBN already exists'}), 400
    finally:
        conn.close()

@app.route('/api/books/<int:book_id>', methods=['PUT'])
def update_book(book_id):
    if not session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    conn = get_db_connection()
    
    # Calculate difference in quantity to adjust availability
    current_book = conn.execute("SELECT quantity, available FROM books WHERE id = ?", (book_id,)).fetchone()
    if not current_book:
        return jsonify({'error': 'Book not found'}), 404
        
    qty_diff = int(data['quantity']) - current_book['quantity']
    new_available = current_book['available'] + qty_diff
    
    if new_available < 0:
        return jsonify({'error': 'Cannot reduce quantity below number of currently borrowed books'}), 400
        
    conn.execute(
        "UPDATE books SET title = ?, author = ?, category = ?, isbn = ?, quantity = ?, available = ? WHERE id = ?",
        (data['title'], data['author'], data['category'], data['isbn'], data['quantity'], new_available, book_id)
    )
    conn.commit()
    conn.close()
    return jsonify({'message': 'Book updated successfully'}), 200

@app.route('/api/books/<int:book_id>', methods=['DELETE'])
def delete_book(book_id):
    if not session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403
        
    conn = get_db_connection()
    # Check if there are unreturned transactions
    active_tx = conn.execute("SELECT * FROM transactions WHERE book_id = ? AND return_date IS NULL", (book_id,)).fetchone()
    if active_tx:
        conn.close()
        return jsonify({'error': 'Cannot delete book. It is currently borrowed.'}), 400
        
    conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Book deleted successfully'}), 200

# === TRANSACTIONS API ===
@app.route('/api/borrow', methods=['POST'])
def borrow_book():
    if 'user_id' not in session or session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.get_json()
    book_id = data.get('book_id')
    user_id = session['user_id']
    
    conn = get_db_connection()
    book = conn.execute("SELECT available FROM books WHERE id = ?", (book_id,)).fetchone()
    
    if not book or book['available'] <= 0:
        conn.close()
        return jsonify({'error': 'Book is not available'}), 400
        
    # Check if user already borrowed this book and hasn't returned it
    existing_tx = conn.execute("SELECT * FROM transactions WHERE user_id = ? AND book_id = ? AND return_date IS NULL", (user_id, book_id)).fetchone()
    if existing_tx:
        conn.close()
        return jsonify({'error': 'You already have this book borrowed'}), 400

    due_date = datetime.now() + timedelta(days=14)
    
    conn.execute("UPDATE books SET available = available - 1 WHERE id = ?", (book_id,))
    conn.execute(
        "INSERT INTO transactions (user_id, book_id, due_date) VALUES (?, ?, ?)",
        (user_id, book_id, due_date)
    )
    conn.commit()
    conn.close()
    return jsonify({'message': 'Book borrowed successfully'}), 200

@app.route('/api/return', methods=['POST'])
def return_book():
    if 'user_id' not in session or session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.get_json()
    tx_id = data.get('transaction_id')
    user_id = session['user_id']
    
    conn = get_db_connection()
    tx = conn.execute("SELECT * FROM transactions WHERE id = ? AND user_id = ? AND return_date IS NULL", (tx_id, user_id)).fetchone()
    
    if not tx:
        conn.close()
        return jsonify({'error': 'Invalid transaction'}), 400
        
    return_date = datetime.now()
    due_date = datetime.strptime(tx['due_date'], '%Y-%m-%d %H:%M:%S.%f')
    fine = 0
    
    if return_date > due_date:
        days_late = (return_date - due_date).days
        fine = days_late * 10  # $10 fine per day late
        
    conn.execute(
        "UPDATE transactions SET return_date = ?, fine = ? WHERE id = ?",
        (return_date, fine, tx_id)
    )
    conn.execute("UPDATE books SET available = available + 1 WHERE id = ?", (tx['book_id'],))
    conn.commit()
    conn.close()
    
    return jsonify({'message': f'Book returned successfully. Fine: ${fine}' if fine > 0 else 'Book returned successfully'}), 200

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    conn = get_db_connection()
    
    if session.get('is_admin'):
        # Admin sees all
        query = """
        SELECT t.id, t.issue_date, t.due_date, t.return_date, t.fine,
               b.title, b.author, u.name as user_name
        FROM transactions t
        JOIN books b ON t.book_id = b.id
        JOIN users u ON t.user_id = u.id
        ORDER BY t.issue_date DESC
        """
        txs = conn.execute(query).fetchall()
    else:
        # User sees theirs
        query = """
        SELECT t.id, t.issue_date, t.due_date, t.return_date, t.fine,
               b.title, b.author
        FROM transactions t
        JOIN books b ON t.book_id = b.id
        WHERE t.user_id = ?
        ORDER BY t.issue_date DESC
        """
        txs = conn.execute(query, (session['user_id'],)).fetchall()
        
    conn.close()
    return jsonify([dict(tx) for tx in txs]), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)
