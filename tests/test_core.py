import io
import json
import urllib.request
from pathlib import Path

import pytest

from onefill.__main__ import valid_url
from onefill.browser import eligible
from onefill.match import suggest
from onefill.profile import database, key_for, read, save


@pytest.mark.parametrize(
    "label,key",
    [
        ("Email Address *", "email"),
        ("الجامعة", "university"),
        ("Field of Study", "major"),
        ("Other email", "custom/other email"),
        ("Preferred language?", "custom/preferred language"),
    ],
)
def test_alias(label, key):
    assert key_for(label) == key


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "file:///etc",
        "https://foo@example.org",
        "javascript:void(0)",
    ],
)
def test_unsafe_url(url):
    assert not valid_url(url)


@pytest.mark.parametrize(
    "kind,label",
    [
        ("password", "Name"),
        ("text", "National ID"),
        ("number", "OTP"),
        ("file", "CV"),
        ("checkbox", "Consent"),
    ],
)
def test_skip(kind, label):
    assert not eligible({"kind": kind, "label": label, "blocked": False, "meta": ""})


def test_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    db = database()
    save(db, "city", "Example")
    db.close()
    assert "city" not in read(database(True))
    db = database()
    assert read(db) == {"city": "Example"}
    save(db, "city", "")
    assert not read(db)


def test_ai_boundary(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    replies = iter(["email", "custom/secret", "submit"])

    def fake(req, timeout):
        assert b"personal@example.org" not in req.data
        assert b"secret" not in req.data
        return io.BytesIO(
            json.dumps({"choices": [{"message": {"content": next(replies)}}]}).encode()
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    keys = {"email": "personal@example.org", "custom/secret": "private"}.keys()
    assert [suggest("How to reach you?", keys) for _ in range(3)] == [
        "email",
        None,
        None,
    ]
