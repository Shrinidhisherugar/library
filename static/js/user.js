document.addEventListener('DOMContentLoaded', () => {
    fetchBooks();
    fetchHistory();
});

// Switch Tab Hook to refresh data
const originalSwitchTab = window.switchTab;
window.switchTab = function(tabId) {
    originalSwitchTab(tabId);
    if (tabId === 'available') fetchBooks();
    if (tabId === 'history') fetchHistory();
}

async function fetchBooks() {
    const search = document.getElementById('search-input').value;
    const res = await fetch(`/api/books?search=${encodeURIComponent(search)}`);
    const books = await res.json();
    
    const grid = document.getElementById('books-grid');
    grid.innerHTML = '';
    
    books.forEach(book => {
        const isAvailable = book.available > 0;
        const card = document.createElement('div');
        card.className = 'glass-card book-card';
        card.innerHTML = `
            <div class="book-info">
                <h3>${book.title}</h3>
                <p><strong>Author:</strong> ${book.author}</p>
                <p><strong>Category:</strong> ${book.category}</p>
                <span class="book-badge ${isAvailable ? 'badge-green' : 'badge-red'}">
                    ${isAvailable ? `${book.available} Available` : 'Out of Stock'}
                </span>
            </div>
            <div class="book-actions">
                <button class="btn primary-btn" ${!isAvailable ? 'disabled' : ''} onclick="borrowBook(${book.id})">
                    Borrow
                </button>
            </div>
        `;
        grid.appendChild(card);
    });
}

async function borrowBook(bookId) {
    try {
        const res = await fetch('/api/borrow', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({book_id: bookId})
        });
        const data = await res.json();
        
        if (res.ok) {
            alert('Book borrowed successfully!');
            fetchBooks();
            fetchHistory();
        } else {
            alert(data.error || 'Failed to borrow book');
        }
    } catch (err) {
        alert('An error occurred');
    }
}

async function fetchHistory() {
    const res = await fetch('/api/transactions');
    const history = await res.json();
    
    const tbody = document.getElementById('history-tbody');
    tbody.innerHTML = '';
    
    history.forEach(tx => {
        const issueDate = new Date(tx.issue_date).toLocaleDateString();
        const dueDate = new Date(tx.due_date).toLocaleDateString();
        const isReturned = tx.return_date !== null;
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${tx.title}</td>
            <td>${tx.author}</td>
            <td>${issueDate}</td>
            <td>${dueDate}</td>
            <td>
                <span class="book-badge ${isReturned ? 'badge-green' : 'badge-red'}">
                    ${isReturned ? 'Returned' : 'Borrowed'}
                </span>
            </td>
            <td>
                ${!isReturned ? `<button class="btn success-btn" onclick="returnBook(${tx.id})">Return</button>` : `-`}
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function returnBook(txId) {
    try {
        const res = await fetch('/api/return', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({transaction_id: txId})
        });
        const data = await res.json();
        
        if (res.ok) {
            alert(data.message);
            fetchHistory();
            fetchBooks();
        } else {
            alert(data.error || 'Failed to return book');
        }
    } catch (err) {
        alert('An error occurred');
    }
}
