# Library Management System

A small full-stack library management system with:

- Python backend API
- SQLite SQL database
- HTML, CSS, and JavaScript frontend
- Book, member, issue, return, and search features

## Run

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:8000
```

The app creates `library.db` automatically from `schema.sql` the first time it starts.

## API

- `GET /api/books`
- `POST /api/books`
- `DELETE /api/books/:id`
- `GET /api/members`
- `POST /api/members`
- `DELETE /api/members/:id`
- `GET /api/loans`
- `POST /api/loans`
- `PUT /api/loans/:id/return`
