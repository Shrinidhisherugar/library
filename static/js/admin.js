document.addEventListener('DOMContentLoaded', () => {
    fetchAdminBooks();
    fetchAdminHistory();
});

// Switch Tab Hook
const originalSwitchTab = window.switchTab;
window.switchTab = function(tabId) {
    originalSwitchTab(tabId);
    if (tabId === 'manage-books') fetchAdminBooks();
    if (tabId === 'all-transactions') fetchAdminHistory();
}

async function fetchAdminBooks() {
    const search = document.getElementById('admin-search-input').value;
    const res = await fetch(`/api/books?search=${encodeURIComponent(search)}`);
    const books = await res.json();
    
    const tbody = document.getElementById('admin-books-tbody');
    tbody.innerHTML = '';
    
    books.forEach(book => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${book.id}</td>
            <td>${book.title}</td>
            <td>${book.author}</td>
            <td>${book.category}</td>
            <td>${book.isbn}</td>
            <td>${book.quantity}</td>
            <td>${book.available}</td>
            <td>
                <button class="btn outline-btn" style="padding: 0.3rem 0.6rem; font-size: 0.8rem;" onclick='openEditBookModal(${JSON.stringify(book).replace(/'/g, "\\'")})'>Edit</button>
                <button class="btn danger-btn" style="padding: 0.3rem 0.6rem; font-size: 0.8rem;" onclick="deleteBook(${book.id})">Del</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function fetchAdminHistory() {
    const res = await fetch('/api/transactions');
    const history = await res.json();
    
    const tbody = document.getElementById('admin-history-tbody');
    tbody.innerHTML = '';
    
    history.forEach(tx => {
        const issueDate = new Date(tx.issue_date).toLocaleDateString();
        const dueDate = new Date(tx.due_date).toLocaleDateString();
        const isReturned = tx.return_date !== null;
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${tx.id}</td>
            <td>${tx.user_name}</td>
            <td>${tx.title}</td>
            <td>${issueDate}</td>
            <td>${dueDate}</td>
            <td>
                <span class="book-badge ${isReturned ? 'badge-green' : 'badge-red'}">
                    ${isReturned ? new Date(tx.return_date).toLocaleDateString() : 'No'}
                </span>
            </td>
            <td>$${tx.fine}</td>
        `;
        tbody.appendChild(tr);
    });
}

async function deleteBook(id) {
    if (!confirm('Are you sure you want to delete this book?')) return;
    
    const res = await fetch(`/api/books/${id}`, { method: 'DELETE' });
    const data = await res.json();
    
    if (res.ok) {
        fetchAdminBooks();
    } else {
        alert(data.error || 'Failed to delete book');
    }
}

// Modal Logic
const modal = document.getElementById('book-modal');
const form = document.getElementById('book-form');

function openAddBookModal() {
    form.reset();
    document.getElementById('book-id').value = '';
    document.getElementById('modal-title').textContent = 'Add New Book';
    document.getElementById('modal-error').textContent = '';
    modal.classList.remove('hidden');
}

function openEditBookModal(book) {
    document.getElementById('book-id').value = book.id;
    document.getElementById('book-title').value = book.title;
    document.getElementById('book-author').value = book.author;
    document.getElementById('book-category').value = book.category;
    document.getElementById('book-isbn').value = book.isbn;
    document.getElementById('book-quantity').value = book.quantity;
    
    document.getElementById('modal-title').textContent = 'Edit Book';
    document.getElementById('modal-error').textContent = '';
    modal.classList.remove('hidden');
}

function closeBookModal() {
    modal.classList.add('hidden');
}

form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const id = document.getElementById('book-id').value;
    const bookData = {
        title: document.getElementById('book-title').value,
        author: document.getElementById('book-author').value,
        category: document.getElementById('book-category').value,
        isbn: document.getElementById('book-isbn').value,
        quantity: parseInt(document.getElementById('book-quantity').value)
    };
    
    const url = id ? `/api/books/${id}` : '/api/books';
    const method = id ? 'PUT' : 'POST';
    
    const res = await fetch(url, {
        method: method,
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(bookData)
    });
    
    const data = await res.json();
    
    if (res.ok) {
        closeBookModal();
        fetchAdminBooks();
    } else {
        document.getElementById('modal-error').textContent = data.error || 'Failed to save book';
    }
});
