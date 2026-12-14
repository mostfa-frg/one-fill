from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from onefill.__main__ import prepare
from onefill.browser import scan
from onefill.profile import database, read


@pytest.fixture
def page(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(
            (Path(__file__).resolve().parents[1] / "onefill" / "demo.html").as_uri()
        )
        yield page
        browser.close()


def respond(monkeypatch, *answers):
    responses = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt: next(responses))


def test_reuse_without_submit(page, monkeypatch):
    db = database(True)
    respond(monkeypatch, "Python", "y", "FILL")
    prepare(page, db)
    page.reload()
    respond(monkeypatch, "FILL")
    prepare(page, db)
    assert page.get_by_label("Preferred programming language").input_value() == "Python"
    assert page.get_by_label("Email address").input_value() == "alex@example.org"
    assert page.locator("select").input_value() == "2027"
    assert page.locator("output").inner_text() == ""
    assert page.locator("form").evaluate("form=>form.checkValidity()")


def test_cancel(page, monkeypatch):
    db = database(True)
    before = read(db)
    respond(monkeypatch, "Python", "y", "")
    prepare(page, db)
    assert read(db) == before
    assert page.locator("input").first.input_value() == ""


def test_skip_and_revalidate(page):
    page.set_content("""<input aria-label="City" value="Keep"><input type="hidden">
    <input type="password" aria-label="Name"><input disabled aria-label="Major">
    <input aria-label="Phone" style="display:none"><input aria-label="Email">""")
    fields = scan(page)
    assert [f.label for f in fields] == ["Email"]
    page.locator("input").last.fill("user edit")
    assert not fields[0].fill("example@example.org")
    assert page.locator("input").last.input_value() == "user edit"
