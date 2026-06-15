CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT,
    category TEXT,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    joined_at TEXT NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL,
    borrowed_at TEXT NOT NULL DEFAULT CURRENT_DATE,
    due_at TEXT NOT NULL,
    returned_at TEXT,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
    FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_loans_book_status ON loans(book_id, returned_at);
CREATE INDEX IF NOT EXISTS idx_loans_member_status ON loans(member_id, returned_at);

INSERT INTO books (title, author, isbn, category, quantity)
SELECT 'The Pragmatic Programmer', 'Andrew Hunt and David Thomas', '9780135957059', 'Programming', 3
WHERE NOT EXISTS (SELECT 1 FROM books);

INSERT INTO books (title, author, isbn, category, quantity)
SELECT 'Clean Code', 'Robert C. Martin', '9780132350884', 'Programming', 2
WHERE (SELECT COUNT(*) FROM books) = 1;

INSERT INTO members (name, email, phone)
SELECT 'Ananya Sharma', 'ananya@example.com', '9876543210'
WHERE NOT EXISTS (SELECT 1 FROM members);

INSERT INTO members (name, email, phone)
SELECT 'Rahul Mehta', 'rahul@example.com', '9123456780'
WHERE (SELECT COUNT(*) FROM members) = 1;
