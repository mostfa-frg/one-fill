import argparse
import os
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error, sync_playwright

from .browser import scan
from .match import suggest
from .profile import FIELDS, database, key_for, read, save


def edit(db):
    print(
        "Enter keeps a value. A single dash deletes it. Use only non-sensitive information."
    )
    old = read(db)
    for key in dict.fromkeys([*FIELDS, *old]):
        value = input(f"{key!r} [{old.get(key, '')!r}] > ").strip()
        if value:
            save(db, key, "" if value == "-" else value)
    while label := input("Custom question (Enter to finish) > ").strip():
        value = input("Reusable answer > ").strip()
        if value:
            save(db, key_for(label), value)


def plan(fields, answers, ai=False):
    proposals = []
    for f in fields:
        key = key_for(f.label)
        source = key
        value = f.choice(answers.get(key, ""))
        remember = False
        if not value and ai and key.startswith("custom/"):
            match = suggest(f.label, answers.keys())
            if match and f.choice(answers[match]):
                source = "AI suggestion / " + match
                value = f.choice(answers[match])
        if not value:
            print("Required" if f.info["required"] else "Optional", repr(f.label))
            options = f.info["options"]
            if options:
                print("Choices", repr(options))
            while True:
                raw = input("Answer (Enter skips) > ").strip()
                if not raw:
                    break
                value = f.choice(raw)
                if value:
                    break
                print("Use the exact choice text.")
            if not value:
                continue
            source = "typed"
            remember = (
                input(f"Save or replace {key!r} for future forms? [y/N] ").lower()
                == "y"
            )
        proposals.append((f, value, source, remember))
    return proposals


def prepare(page, db, ai=False):
    url = page.url
    fields = scan(page)
    try:
        proposals = plan(fields, read(db), ai)
        if not proposals:
            print(
                "No proposed changes. Check unsupported or prefilled controls in the browser."
            )
            return
        print(
            "\nReview proposed changes for", repr(urlsplit(url).netloc or "local demo")
        )
        for field, value, source, remember in proposals:
            print(
                f"  {field.label!r} <- {value!r} ({source!r})",
                "+ save" if remember else "",
            )
        print("Sites can read or autosave values as soon as they are filled.")
        if input("Type FILL to apply these changes > ") != "FILL":
            print("Cancelled. No changes made.")
            return
        print("\nFill report")
        for f, value, source, remember in proposals:
            if page.url != url:
                print("Page changed. Stopping.")
                break
            if f.fill(value):
                print(f"  Filled {f.label!r} = {value!r}")
                if remember:
                    save(db, key_for(f.label), value)
            else:
                print(f"  Check manually {f.label!r} (changed, unavailable or invalid)")
    finally:
        for f in fields:
            f.node.dispose()


def valid_url(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and bool(parts.hostname) and parts.username is None


def main():
    parser = argparse.ArgumentParser(description="Prepare a form in a visible browser.")
    parser.add_argument("command", choices=["profile", "demo", "apply"])
    parser.add_argument("url", nargs="?")
    parser.add_argument(
        "--ai",
        action="store_true",
        help="Send unmatched labels and standard key names to OpenAI",
    )
    args = parser.parse_args()
    demo = args.command == "demo"
    with closing(database(demo)) as db:
        if args.command == "profile":
            return edit(db)
        url = (
            Path(__file__).with_name("demo.html").as_uri()
            if demo
            else args.url or input("HTTPS form URL > ").strip()
        )
        if not demo and not valid_url(url):
            parser.error("Use an HTTPS URL without embedded credentials.")
        if args.ai and not os.getenv("OPENAI_API_KEY"):
            parser.error("Set OPENAI_API_KEY or omit --ai.")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=90)
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded")
            while not page.is_closed():
                if (demo and page.url != url) or (not demo and not valid_url(page.url)):
                    print("Unsupported destination. Stopping.")
                    break
                print(
                    "Check the destination in Chromium.",
                    repr(urlsplit(page.url).netloc or "local demo"),
                )
                if args.ai:
                    print(
                        "AI mode sends unmatched labels and standard key names to OpenAI."
                    )
                if input("Enter to scan this step, q to quit > ").strip():
                    break
                prepare(page, db, args.ai)
                print(
                    "Review in Chromium. Click Next or Submit yourself if ready. Rescan for new fields."
                )
            browser.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")
    except Error as err:
        raise SystemExit(f"Browser error: {err}") from None
