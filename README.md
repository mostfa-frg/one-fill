# One Fill

[![Tests](https://github.com/mostfa-frg/one-fill/actions/workflows/tests.yml/badge.svg)](https://github.com/mostfa-frg/one-fill/actions/workflows/tests.yml)

A personal browser agent for students and job seekers. Fill in your profile once, reuse it across applications, and teach One Fill a new answer when a question comes up. You review each proposed batch and keep control of submission.

**Python · Playwright · SQLite · Optional OpenAI matching**

## Try it in two minutes

Use Python 3.11 or newer. In Windows PowerShell, run the following.

```powershell
git clone https://github.com/mostfa-frg/one-fill.git
cd one-fill
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m onefill demo
```

On macOS or Linux, create the environment with `python3 -m venv .venv` and activate with `source .venv/bin/activate`.

1. A visible Chromium window opens a local fellowship application. Press Enter in the terminal to scan it.
2. Five fields already match a fictional profile. Type `Python` for the preferred programming language and enter `y` to remember it.
3. Check all six proposals. Type `FILL` to watch them appear. The practice button stays untouched.
4. Refresh the browser and press Enter in the terminal. All six answers should now appear in the preview. Enter `q` at the scan prompt to exit.

The demo uses its own database. No API key is needed.

## Prepare a real application

```powershell
python -m onefill profile
python -m onefill apply
```

Paste an HTTPS link when prompted. Check the destination after redirects, finish any sign-in yourself and wait for the form to appear. A blank answer skips a question. To cancel a batch, press Enter instead of typing `FILL`. Check the fill report and browser for errors. For multi-step forms, click Next yourself, then scan again. Only you click Submit. Closing the session discards unsaved browser state.

Run `profile` again to edit answers. Enter keeps a value and a single dash removes it. Save only reusable facts. Leave role-specific essays, salary expectations and consent decisions for individual review.

## How the agent works

| Stage | Decision |
| --- | --- |
| Observe | Read visible, empty controls using native labels, ARIA references, question headings and fallback hints. |
| Match | Resolve English and common Arabic aliases locally. Look up custom questions by normalized wording. |
| Ask | Suggest a known key with optional AI, or ask for missing information. Confirm whether to remember each new answer. |
| Review | Show the destination, values, sources and pending saves. Wait for explicit approval. |
| Act | Recheck each element, fill it and read it back. Save approved answers only after successful validation. |
| Repeat | Stop for manual review. Rescan after conditional questions appear or the user advances. |

### Optional AI

Set `OPENAI_API_KEY` in your shell using a secret manager. Run `python -m onefill apply --ai`. The default model is `gpt-4o`. Override it with `ONEFILL_MODEL` if needed. Provider charges may apply.

The model receives unmatched question labels and populated standard key names. Labels can themselves contain private text. Saved values, custom answer keys and full-page HTML are excluded from the request. The only accepted output is an allowed key. The model cannot choose browser actions. If matching fails, the CLI asks you.

## Boundaries and privacy

- Use trusted sites only. Pages can read values, autosave or trigger actions on input even before you click Submit. The agent itself never clicks navigation or submission buttons.
- Answers are **plaintext SQLite** in `~/.onefill/profile.sqlite3` and `~/.onefill/demo.sqlite3`. Close the CLI and delete the corresponding file to reset it. The terminal displays proposed values. Avoid screen sharing with real data.
- Custom answers are shared across sites by normalized label. Identical wording may have different meanings. Review every match. Sensitive field filtering is best effort. Never store passwords, identity numbers, payment information or login codes.
- Supports standard text, email, telephone, URL, number, date, textarea and single-select controls in the main document. Native controls on Google Forms, Typeform and career sites may work. Dedicated platform adapters and live-site verification are pending. Handle custom widgets, radio groups, checkboxes, file uploads, embedded frames and CAPTCHAs manually.

## Development

```bash
python -m pip install pytest
python -m pytest -q
```

Browser tests use headless Chromium and local HTML. The AI boundary test uses a mock. Run `python -m pytest -q tests/test_core.py` for just the offline unit tests.

Next experiments include accessible radio groups, per-site memory scopes and a labeled benchmark for measuring incorrect matches across application templates.

[MIT license](LICENSE)
