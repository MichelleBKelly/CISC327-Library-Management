"""Shared setup for the Assignment 4 Playwright end-to-end tests.

The tests drive a real Chromium browser against a real HTTP server. They do
not use Flask's test_client().

Where the server comes from:

* By default, this file starts the existing Flask app (``create_app()``) on a
  free local port in a background thread for the whole test session, then
  stops it afterwards. No separate terminal is needed.
* If ``--base-url`` is given (for example ``--base-url http://127.0.0.1:5000``
  after starting ``python run.py`` yourself), the tests use that server
  instead and nothing is started here.

The app keeps its data in memory, so a long-running server may already hold
books, members and loans. Each test therefore creates its own uniquely named
records and finds them on the page by those names, never by fixed IDs.
"""

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app


@pytest.fixture(scope="session")
def base_url(pytestconfig):
    """Override pytest-playwright's base_url so page.goto("/ui/books") works."""
    external_url = pytestconfig.getoption("--base-url")
    if external_url:
        yield external_url.rstrip("/")
        return

    app = create_app()
    # Port 0 asks the operating system for any free port, so the tests never
    # clash with a copy of the app you already have running on port 5000.
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
