"""Observe a page and bind each proposal to the exact element observed."""

import re
from dataclasses import dataclass

from playwright.sync_api import ElementHandle, Error

from .profile import normalize

INSPECT = """el => {
  const text = node => node?.innerText?.trim();
  const refs = (el.getAttribute('aria-labelledby') || '').split(/\\s+/)
    .map(id => text(document.getElementById(id))).filter(Boolean).join(' ');
  const label = el.labels?.[0]?.cloneNode(true);
  label?.querySelectorAll('input,select,textarea,button').forEach(n=>n.remove());
  const title = el.closest('[role=listitem]')?.querySelector('[role=heading]');
  const question = refs || label?.textContent.trim() || text(title) ||
    el.getAttribute('aria-label') || el.placeholder || el.name || '';
  return {
    label: question.trim(), kind: el.type,
    meta: [el.name, el.id, el.autocomplete, el.placeholder].join(' '),
    blocked: !el.isConnected || el.matches(':disabled, [readonly], [aria-disabled=true]') ||
      !!el.closest('[aria-hidden=true], [inert]') || !!el.value ||
      !el.checkVisibility({opacityProperty:true,visibilityProperty:true}),
    options: el.options ? Array.from(el.options).filter(o=>o.value && !o.disabled).map(o=>o.label) : [],
    required: el.required || el.getAttribute('aria-required')==='true'
  };
}"""
PRIVATE = re.compile(
    r"password|passcode|otp|one time|credit card|card number|cc number|cc csc|cvv|passport|national id|social security|\b(ssn|pin|iban)\b|bank account|verification code|كلمة المرور|الرقم القومي"
)
TYPES = {"text", "email", "url", "number", "tel", "textarea", "date", "select-one"}


def eligible(info):
    label = info["label"]
    return (
        info["kind"] in TYPES
        and not info["blocked"]
        and 0 < len(label) <= 200
        and bool(normalize(label))
        and not PRIVATE.search(normalize(label + " " + info["meta"]))
    )


@dataclass
class Field:
    node: ElementHandle
    info: dict

    @property
    def label(self):
        return self.info["label"]

    def choice(self, value):
        if self.info["kind"] != "select-one":
            return value
        matches = [v for v in self.info["options"] if v.casefold() == value.casefold()]
        return matches[0] if len(matches) == 1 else None

    def fill(self, value):
        try:
            if not self.node.is_visible() or self.node.evaluate(INSPECT) != self.info:
                return False
            if self.info["kind"] == "select-one":
                self.node.select_option(label=value, timeout=2000)
                actual = self.node.evaluate("el=>el.selectedOptions[0]?.label")
            else:
                self.node.fill(value, timeout=2000)
                actual = self.node.input_value()
            return actual == value and self.node.evaluate("el=>el.validity.valid")
        except Error:
            return False


def scan(page):
    fields = []
    for node in page.query_selector_all("input, textarea, select"):
        info = node.evaluate(INSPECT)
        if eligible(info) and node.is_visible():
            fields.append(Field(node, info))
        else:
            node.dispose()
    return fields
