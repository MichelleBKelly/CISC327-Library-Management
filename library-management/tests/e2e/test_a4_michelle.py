"""Assignment 4 end-to-end browser tests: Michelle Kelly.

Both tests use the existing HTML interface only (Books, Members and Loans
pages), the way a librarian would: navigate, fill in forms, click buttons,
and read the tables.

1. test_librarian_checks_out_and_returns_a_book
   Success workflow across all three pages: add a book and a member, check
   the book out, confirm the loan and the reduced copy count, return it, and
   confirm the copy comes back.

2. test_checkout_of_last_copy_blocks_second_member
   Boundary workflow: a book with exactly one copy. The first checkout takes
   the last copy; a second member's checkout must be refused with a visible
   error, and no loan may be recorded for them.

Data isolation: the app stores everything in memory. Each test creates its
own records with a unique suffix and looks them up by that text, so the
tests do not depend on each other, on the order they run in, or on data
already in the server.
"""

import re
import uuid
from datetime import date, timedelta

from playwright.sync_api import Locator, Page, expect

# The loan period the app applies at checkout (app/models/loan.py).
LOAN_PERIOD_DAYS = 14

# Column positions in each page's table, matching the <th> order in the
# templates. Used to read one cell of a row.
BOOK_ID, BOOK_TOTAL, BOOK_AVAILABLE = 0, 4, 5
MEMBER_ID = 0
LOAN_BOOK_ID, LOAN_MEMBER_ID = 1, 2
LOAN_DATE, LOAN_DUE_DATE, LOAN_RETURN_DATE = 3, 4, 5


# --------------------------------------------------------------------------
# Helpers: each one is a small piece of what a user does in the browser.
# --------------------------------------------------------------------------

def unique(label: str) -> str:
    """Return label plus a short random suffix, e.g. 'E2E Book 3f9a1c2b'."""
    return f"{label} {uuid.uuid4().hex[:8]}"


def cell(row: Locator, column: int) -> Locator:
    """One <td> of a table row, by position."""
    return row.get_by_role("cell").nth(column)


def row_containing(page: Page, text: str) -> Locator:
    """The table row whose text includes `text`. Expects exactly one."""
    row = page.get_by_role("row").filter(has_text=text)
    expect(row).to_have_count(1)
    return row


def loan_rows(page: Page, book_id: str, member_id: str | None = None) -> Locator:
    """Rows of the Loans table for a book (and optionally a member).

    The Loans table shows numeric IDs, so match the Book ID / Member ID cells
    exactly rather than searching the whole row for a number.
    """
    rows = page.get_by_role("row").filter(
        has=page.locator(f"td:nth-child({LOAN_BOOK_ID + 1})", has_text=re.compile(rf"^{book_id}$"))
    )
    if member_id is not None:
        rows = rows.filter(
            has=page.locator(
                f"td:nth-child({LOAN_MEMBER_ID + 1})", has_text=re.compile(rf"^{member_id}$")
            )
        )
    return rows


def add_book(page: Page, title: str, total_copies: int) -> str:
    """Add a book on the Books page and return the ID the app gave it."""
    page.goto("/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("E2E Author")
    page.get_by_label("ISBN", exact=True).fill(uuid.uuid4().hex[:13])
    page.get_by_label("Total Copies", exact=True).fill(str(total_copies))
    page.get_by_role("button", name="Add Book").click()

    # The form posts and redirects back to /ui/books, where the new row shows.
    expect(page).to_have_url(re.compile(r"/ui/books$"))
    row = row_containing(page, title)
    expect(cell(row, BOOK_TOTAL)).to_have_text(str(total_copies))
    expect(cell(row, BOOK_AVAILABLE)).to_have_text(str(total_copies))
    return cell(row, BOOK_ID).inner_text().strip()


def add_member(page: Page, name: str) -> str:
    """Add a member on the Members page and return the ID the app gave it."""
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    page.goto("/ui/members")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_role("button", name="Add Member").click()

    expect(page).to_have_url(re.compile(r"/ui/members$"))
    row = row_containing(page, name)
    expect(row).to_contain_text(email)
    return cell(row, MEMBER_ID).inner_text().strip()


def check_out(page: Page, book_id: str, member_id: str) -> None:
    """Submit the Check Out form on the Loans page."""
    page.goto("/ui/loans")
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(member_id)
    page.get_by_role("button", name="Check Out").click()


def expect_available_copies(page: Page, title: str, expected: int) -> None:
    """Open the Books page and check the Available column for one book."""
    page.goto("/ui/books")
    row = row_containing(page, title)
    expect(cell(row, BOOK_AVAILABLE)).to_have_text(str(expected))


# --------------------------------------------------------------------------
# Test 1: successful workflow
# --------------------------------------------------------------------------

def test_librarian_checks_out_and_returns_a_book(page: Page):
    title = unique("E2E Circulation Book")
    book_id = add_book(page, title, total_copies=2)
    member_id = add_member(page, unique("E2E Borrower"))

    # Check out one of the two copies.
    check_out(page, book_id, member_id)

    # Success redirects back to the Loans page with a new loan row.
    expect(page).to_have_url(re.compile(r"/ui/loans$"))
    loan = loan_rows(page, book_id, member_id)
    expect(loan).to_have_count(1)

    today = date.today()
    expect(cell(loan, LOAN_DATE)).to_have_text(today.isoformat())
    expect(cell(loan, LOAN_DUE_DATE)).to_have_text(
        (today + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()
    )
    expect(cell(loan, LOAN_RETURN_DATE)).to_have_text("-")
    expect(loan.get_by_role("button", name="Return")).to_be_visible()

    # The Books page shows one copy fewer available, but the same total.
    expect_available_copies(page, title, expected=1)

    # Return the book from the Loans page.
    page.goto("/ui/loans")
    loan = loan_rows(page, book_id, member_id)
    loan.get_by_role("button", name="Return").click()

    expect(page).to_have_url(re.compile(r"/ui/loans$"))
    loan = loan_rows(page, book_id, member_id)
    expect(loan).to_have_count(1)
    expect(cell(loan, LOAN_RETURN_DATE)).to_have_text(today.isoformat())
    # A returned loan can't be returned again, so its Return button is gone.
    expect(loan.get_by_role("button", name="Return")).to_have_count(0)

    # Both copies are available again.
    expect_available_copies(page, title, expected=2)


# --------------------------------------------------------------------------
# Test 2: boundary / invalid-input workflow
# --------------------------------------------------------------------------

def test_checkout_of_last_copy_blocks_second_member(page: Page):
    title = unique("E2E Single Copy Book")
    book_id = add_book(page, title, total_copies=1)
    first_member_id = add_member(page, unique("E2E First Borrower"))
    second_member_id = add_member(page, unique("E2E Second Borrower"))

    # The first member takes the only copy: allowed, and it hits zero.
    check_out(page, book_id, first_member_id)
    expect(page).to_have_url(re.compile(r"/ui/loans$"))
    expect(loan_rows(page, book_id, first_member_id)).to_have_count(1)
    expect_available_copies(page, title, expected=0)

    # The second member tries to borrow the same book: one past the limit.
    check_out(page, book_id, second_member_id)

    # The app re-renders the Loans page with an error instead of redirecting.
    expect(page.get_by_text("No copies available", exact=True)).to_be_visible()

    # No loan was created for the second member; the book still has one loan.
    expect(loan_rows(page, book_id, second_member_id)).to_have_count(0)
    expect(loan_rows(page, book_id)).to_have_count(1)

    # The refused checkout did not change the stock: still 0 of 1, not -1.
    expect_available_copies(page, title, expected=0)
    row = row_containing(page, title)
    expect(cell(row, BOOK_TOTAL)).to_have_text("1")
