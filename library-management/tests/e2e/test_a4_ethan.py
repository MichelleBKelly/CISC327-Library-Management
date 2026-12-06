"""Assignment 4 end-to-end browser tests: Ethan Lee.

Both tests use the existing HTML interface only (Books and Members pages),
the way a librarian would: navigate, fill in forms, click buttons, and read
the tables.

1. test_librarian_adds_and_deletes_a_book
   Success workflow on the Books page: add a book, confirm every column of
   the new row, delete it, and confirm it is gone from the catalog.

2. test_member_with_duplicate_card_number_is_rejected
   Invalid-input workflow on the Members page: register a member with a
   library card number, then try to register a second member with the same
   card number. The app must show an error and must not add the second
   member, and the first member must be left unchanged.

Data isolation: the app stores everything in memory. Each test creates its
own records with a unique suffix and looks them up by that text, so the
tests do not depend on each other, on the order they run in, or on data
already in the server.
"""

import re
import uuid

from playwright.sync_api import Locator, Page, expect

# Column positions in each page's table, matching the <th> order in the
# templates. Used to read one cell of a row.
BOOK_TITLE, BOOK_AUTHOR, BOOK_ISBN, BOOK_TOTAL, BOOK_AVAILABLE = 1, 2, 3, 4, 5
MEMBER_NAME, MEMBER_EMAIL, MEMBER_CARD = 1, 2, 3


def unique(label: str) -> str:
    """Return label plus a short random suffix, e.g. 'E2E Book 3f9a1c2b'."""
    return f"{label} {uuid.uuid4().hex[:8]}"


def cell(row: Locator, column: int) -> Locator:
    """One <td> of a table row, by position."""
    return row.get_by_role("cell").nth(column)


def rows_containing(page: Page, text: str) -> Locator:
    """Every table row whose text includes `text`."""
    return page.get_by_role("row").filter(has_text=text)


def register_member(page: Page, name: str, email: str, card_number: str) -> None:
    """Fill in and submit the Add a Member form."""
    page.goto("/ui/members")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Card number", exact=True).fill(card_number)
    page.get_by_role("button", name="Add Member").click()


# --------------------------------------------------------------------------
# Test 1: successful workflow
# --------------------------------------------------------------------------

def test_librarian_adds_and_deletes_a_book(page: Page):
    title = unique("E2E Catalog Book")
    author = unique("E2E Author")
    isbn = uuid.uuid4().hex[:13]

    page.goto("/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill(author)
    page.get_by_label("ISBN", exact=True).fill(isbn)
    page.get_by_label("Total Copies", exact=True).fill("3")
    page.get_by_role("button", name="Add Book").click()

    # The form posts and redirects back to /ui/books, where the new row shows
    # exactly what was entered, with every copy available.
    expect(page).to_have_url(re.compile(r"/ui/books$"))
    row = rows_containing(page, title)
    expect(row).to_have_count(1)
    expect(cell(row, BOOK_TITLE)).to_have_text(title)
    expect(cell(row, BOOK_AUTHOR)).to_have_text(author)
    expect(cell(row, BOOK_ISBN)).to_have_text(isbn)
    expect(cell(row, BOOK_TOTAL)).to_have_text("3")
    expect(cell(row, BOOK_AVAILABLE)).to_have_text("3")

    # Delete the book from its own row.
    row.get_by_role("button", name="Delete").click()

    expect(page).to_have_url(re.compile(r"/ui/books$"))
    expect(rows_containing(page, title)).to_have_count(0)
    # Reloading confirms the delete was stored, not just hidden.
    page.reload()
    expect(rows_containing(page, title)).to_have_count(0)


# --------------------------------------------------------------------------
# Test 2: invalid-input workflow
# --------------------------------------------------------------------------

def test_member_with_duplicate_card_number_is_rejected(page: Page):
    card_number = f"CARD-{uuid.uuid4().hex[:8]}"
    first_name = unique("E2E Card Holder")
    first_email = f"{uuid.uuid4().hex[:8]}@example.com"
    second_name = unique("E2E Duplicate Card")

    # The first member registers with the card: allowed.
    register_member(page, first_name, first_email, card_number)
    expect(page).to_have_url(re.compile(r"/ui/members$"))
    first_row = rows_containing(page, first_name)
    expect(first_row).to_have_count(1)
    expect(cell(first_row, MEMBER_CARD)).to_have_text(card_number)

    # A second person tries to register with the same card number.
    register_member(
        page, second_name, f"{uuid.uuid4().hex[:8]}@example.com", card_number
    )

    # The app re-renders the Members page with an error instead of redirecting.
    expect(page.get_by_text("Card number already in use", exact=True)).to_be_visible()

    # The second member was not added, and only one member holds the card.
    expect(rows_containing(page, second_name)).to_have_count(0)
    expect(rows_containing(page, card_number)).to_have_count(1)

    # The first member is still there and unchanged after a fresh load.
    page.goto("/ui/members")
    first_row = rows_containing(page, first_name)
    expect(first_row).to_have_count(1)
    expect(cell(first_row, MEMBER_EMAIL)).to_have_text(first_email)
    expect(cell(first_row, MEMBER_CARD)).to_have_text(card_number)
