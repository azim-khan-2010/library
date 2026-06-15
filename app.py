from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "frontend"
DB_PATH = BASE_DIR / "library.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def row_to_dict(row):
    return {key: row[key] for key in row.keys()}


class LibraryHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/books":
            return self.send_books()
        if path == "/api/members":
            return self.send_members()
        if path == "/api/loans":
            return self.send_loans()
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/books":
            return self.create_book()
        if path == "/api/members":
            return self.create_member()
        if path == "/api/loans":
            return self.create_loan()
        self.send_error(404, "Not found")

    def do_PUT(self):
        path = urlparse(self.path).path
        if path.startswith("/api/loans/") and path.endswith("/return"):
            loan_id = path.split("/")[3]
            return self.return_loan(loan_id)
        self.send_error(404, "Not found")

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path.startswith("/api/books/"):
            return self.delete_record("books", path.split("/")[3])
        if path.startswith("/api/members/"):
            return self.delete_record("members", path.split("/")[3])
        self.send_error(404, "Not found")

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
            return None

    def send_json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_books(self):
        with get_db() as conn:
            rows = conn.execute(
                """
                SELECT b.*,
                       b.quantity - SUM(
                           CASE
                               WHEN l.id IS NOT NULL AND l.returned_at IS NULL THEN 1
                               ELSE 0
                           END
                       ) AS available
                FROM books b
                LEFT JOIN loans l ON l.book_id = b.id
                GROUP BY b.id
                ORDER BY b.title
                """
            ).fetchall()
        self.send_json([row_to_dict(row) for row in rows])

    def send_members(self):
        with get_db() as conn:
            rows = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
        self.send_json([row_to_dict(row) for row in rows])

    def send_loans(self):
        with get_db() as conn:
            rows = conn.execute(
                """
                SELECT l.id, l.borrowed_at, l.due_at, l.returned_at,
                       b.title AS book_title, m.name AS member_name
                FROM loans l
                JOIN books b ON b.id = l.book_id
                JOIN members m ON m.id = l.member_id
                ORDER BY COALESCE(l.returned_at, '9999-12-31'), l.due_at
                """
            ).fetchall()
        self.send_json([row_to_dict(row) for row in rows])

    def create_book(self):
        payload = self.read_json()
        if payload is None:
            return
        title = payload.get("title", "").strip()
        author = payload.get("author", "").strip()
        isbn = payload.get("isbn", "").strip()
        category = payload.get("category", "").strip()
        quantity = int(payload.get("quantity") or 1)
        if not title or not author or quantity < 1:
            return self.send_json({"error": "Title, author, and quantity are required."}, 400)

        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, category, quantity) VALUES (?, ?, ?, ?, ?)",
                (title, author, isbn, category, quantity),
            )
        self.send_json({"id": cursor.lastrowid}, 201)

    def create_member(self):
        payload = self.read_json()
        if payload is None:
            return
        name = payload.get("name", "").strip()
        email = payload.get("email", "").strip()
        phone = payload.get("phone", "").strip()
        if not name:
            return self.send_json({"error": "Member name is required."}, 400)

        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (name, email, phone),
            )
        self.send_json({"id": cursor.lastrowid}, 201)

    def create_loan(self):
        payload = self.read_json()
        if payload is None:
            return
        book_id = int(payload.get("book_id") or 0)
        member_id = int(payload.get("member_id") or 0)
        due_at = payload.get("due_at", "").strip()
        if not book_id or not member_id or not due_at:
            return self.send_json({"error": "Book, member, and due date are required."}, 400)

        with get_db() as conn:
            available = conn.execute(
                """
                SELECT quantity - (
                    SELECT COUNT(*) FROM loans
                    WHERE book_id = books.id AND returned_at IS NULL
                ) AS available
                FROM books
                WHERE id = ?
                """,
                (book_id,),
            ).fetchone()
            if available is None:
                return self.send_json({"error": "Book not found."}, 404)
            if available["available"] <= 0:
                return self.send_json({"error": "No copies available for this book."}, 409)

            cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, due_at) VALUES (?, ?, ?)",
                (book_id, member_id, due_at),
            )
        self.send_json({"id": cursor.lastrowid}, 201)

    def return_loan(self, loan_id):
        with get_db() as conn:
            cursor = conn.execute(
                "UPDATE loans SET returned_at = CURRENT_DATE WHERE id = ? AND returned_at IS NULL",
                (loan_id,),
            )
        if cursor.rowcount == 0:
            return self.send_json({"error": "Active loan not found."}, 404)
        self.send_json({"ok": True})

    def delete_record(self, table, record_id):
        with get_db() as conn:
            cursor = conn.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
        if cursor.rowcount == 0:
            return self.send_json({"error": "Record not found."}, 404)
        self.send_json({"ok": True})


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), LibraryHandler)
    print("Library Management System running at http://127.0.0.1:8000")
    server.serve_forever()
