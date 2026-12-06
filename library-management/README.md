# Library Management System (LMS)

A small Flask REST API for tracking books, members, and loans. Data is stored
**in memory** (plain Python objects, no database) and is reset every time the
app restarts — this project is meant to run before you've covered databases.

## Prerequisites

- Python 3.12+
- Docker Desktop (or Docker Engine) for the containerized run
- Playwright Chromium (installed once after pip install)

## Setup

From the `library-management/` folder:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
python run.py
```

The API and HTML UI listen on `0.0.0.0:5000` (reachable at `http://127.0.0.1:5000`).

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete books and members, and check
books in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Books | `/ui/books` |
| Members | `/ui/members` |
| Loans | `/ui/loans` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Book**: `id, title, author, isbn, total_copies, available_copies`
- **Member**: `id, name, email, membership_date, card_number`
- **Loan**: `id, book_id, member_id, loan_date, due_date, return_date`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/books` | List all books |
| POST | `/books` | Create a book |
| GET | `/books/<id>` | Get one book |
| PUT | `/books/<id>` | Update a book |
| DELETE | `/books/<id>` | Delete a book |
| GET | `/members` | List members. Optional `search` matches the name, and optional `card_number` matches the library card. |
| POST | `/members` | Create a member. Optional `card_number` is the library card number. A repeated card number returns 409. |
| GET | `/members/<id>` | Get one member |
| PUT | `/members/<id>` | Update a member |
| DELETE | `/members/<id>` | Delete a member |
| POST | `/loans` | Check out a book (`book_id`, `member_id`). Fails with 404 if the book or member does not exist, and with 409 if no copies remain or another member is first in the hold queue. Checking out fulfills that member's hold. |
| PUT | `/loans/<id>/return` | Return a loaned book. If another member is waiting on a hold, the API attempts a simulated hold-available notification and includes `hold_notification_attempted` / `hold_notified` in the JSON response. A failed notification does not undo the return. |
| PUT | `/loans/<id>/renew` | Extend the due date by 14 days. Fails with 409 when another member is waiting for the book. |
| GET | `/loans/<id>/fine` | Report the overdue fine at $0.25 per day. A returned loan still calculates through today; that defect is documented in the group report. |
| GET | `/loans?member_id=&book_id=` | Look up loans by member id, book id, or both |
| GET | `/reservations` | List holds. Optional `book_id` and `member_id` filters. |
| POST | `/reservations` | Place a hold (`book_id`, `member_id`) |

## Tests

Unit / API tests (no browser):

```bash
pytest --ignore=tests/e2e
```

### End-to-end (Playwright)

Start the app in one terminal (`python run.py`), then in another:

```bash
python -m pytest tests/e2e -v --headed
```

E2E files:

- `tests/e2e/test_a4_ethan_lee.py`
- `tests/e2e/test_a4_michelle_kelly.py`

Each scenario creates its own data so tests stay independent despite the in-memory store.

## Docker

From the **repository root** (the folder that contains this `library-management/` directory):

```bash
docker build -t cisc327-a4 .
docker run --rm -p 5000:5000 cisc327-a4
```

Open `http://127.0.0.1:5000/` in a browser. Stop the container with Ctrl+C (or `docker stop` if started detached).

Run the same E2E suite against the container (app must not also be running locally on port 5000):

```bash
# terminal 1 — container
docker run --rm -p 5000:5000 cisc327-a4

# terminal 2 — from library-management/
python -m pytest tests/e2e -v --headed
```

**Note:** data is in memory only. Stopping the container (or local Flask process) clears books, members, and loans.
