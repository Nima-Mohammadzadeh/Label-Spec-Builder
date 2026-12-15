"""V2.22 PROOF INFO block reader.

The artwork template carries a small labelled text block, for example:

    PROOF INFO
    Customer: Acme Foods
    Type: UPC
    UPC / Item Number: 012345678905
    Item Description: 16 oz Peanut Butter
    Label Size: 4 x 6 in
    Replaces Proof ID: PF-1A2B3C4D5E6F7A8B
    Approval Date: 2026-12-10
    Approval Reference: Email from J. Smith 12/10

The monitor reads it from the PDF text to pre-fill the review. Values are
suggestions only: an operator still checks them and confirms the customer
approval before anything is published. The block must stay live text in the
PDF (not converted to outlines) or it cannot be read.
"""
from __future__ import annotations
import re
from datetime import date

from proof_lookup import ID_RE

MARKER = re.compile(r'(?i)PROOF\s*INFO(?:RMATION)?\b')
# Longest labels first so "Customer Approval Date" is not read as "Customer".
LABELS = [
    ('approval_date', r'(?:Customer\s+)?Approval\s+Date'),
    ('approval_reference', r'Approval\s+(?:Reference|Ref\.?|Evidence)'),
    ('replaces', r'Replaces(?:\s+Proof\s+ID)?'),
    ('item', r'UPC\s*/\s*Item\s+(?:Number|No\.?|#)'),
    ('description', r'Item\s+Description'),
    ('size', r'Label\s+Size'),
    ('customer', r'Customer(?:\s+Name)?'),
    ('classification', r'(?:Item\s+)?Type'),
]
# Without the PROOF INFO heading only labels too specific to appear in artwork are trusted.
SPECIFIC = {'approval_date', 'approval_reference', 'replaces', 'item'}
LABEL_RE = re.compile(r'(?im)(?<![A-Za-z])(' + '|'.join(f'(?P<{k}>{p})' for k, p in LABELS) + r')\s*:')
SIZE_RE = re.compile(r'(?i)(\d+(?:\.\d+)?)\s*(?:["″]|in(?:ch(?:es)?)?|mm|cm)?\s*[x×]\s*(\d+(?:\.\d+)?)\s*(mm|cm|in(?:ch(?:es)?)?|["″])?(?![\w.])')
UNITS = {'"': 'in', '″': 'in', 'in': 'in', 'inch': 'in', 'inches': 'in', 'mm': 'mm', 'cm': 'cm'}


def _clean(v):
    v = ' '.join((v or '').replace('\x00', '').split()).strip(' :;|')
    return '' if v.casefold() in ('', 'n/a', 'na', 'none', '-', 'tbd') else v[:180]


def extract(text):
    """Raw labelled values from PDF text, or {} if no usable block."""
    text = text or ''
    m = MARKER.search(text)
    region = text[m.end():m.end() + 2500] if m else text
    hits = [(x, next(k for k, _ in LABELS if x.group(k))) for x in LABEL_RE.finditer(region)]
    found = {}
    for i, (x, key) in enumerate(hits):
        if not m and key not in SPECIFIC:
            continue
        end = hits[i + 1][0].start() if i + 1 < len(hits) else len(region)
        chunk = region[x.end():end]
        lines = [l for l in chunk.splitlines() if l.strip()]
        # Value is on the label's own line, or on the next line when extraction split them.
        first = chunk.split('\n', 1)[0]
        value = _clean(first) if first.strip() else (_clean(lines[0]) if lines else '')
        found.setdefault(key, set()).add(value)
    result = {}
    for k, values in found.items():
        values = values - {''}
        if len(values) == 1:
            result[k] = values.pop()
    return result


def _size(v):
    m = SIZE_RE.search(v)
    if not m:
        return v
    a, b, u = m.groups()
    u = UNITS.get((u or '').casefold(), '')
    if not u:
        tail = re.search(r'(?i)\b(mm|cm|in(?:ch(?:es)?)?)\b|["″]', v)
        u = UNITS.get(tail.group(0).casefold(), '') if tail else ''
    return f'{a} x {b}' + (f' {u}' if u else '')


def normalise(raw):
    out = {k: raw[k] for k in ('customer', 'item', 'description', 'approval_reference') if raw.get(k)}
    if out.get('item'):
        digits = re.sub(r'[\s-]', '', out['item'])
        if re.fullmatch(r'\d{8,14}', digits):
            out['item'] = digits
    t = raw.get('classification', '').replace(' ', '').casefold()
    if t in ('upc', 'non-upc', 'nonupc'):
        out['classification'] = 'UPC' if t == 'upc' else 'Non-UPC'
    elif re.fullmatch(r'\d{8,14}', out.get('item', '')):
        out['classification'] = 'UPC'
    if out.get('classification') == 'UPC' and not re.fullmatch(r'\d{8,14}', out.get('item', '')):
        out.pop('classification')  # inconsistent: let the operator decide
    if raw.get('size'):
        out['size'] = _size(raw['size'])
    rep = ID_RE.search(raw.get('replaces', ''))
    if rep:
        out['replaces'] = rep.group(0).upper()
    try:
        out['approval_date'] = date.fromisoformat(raw.get('approval_date', '')).isoformat()
    except ValueError:
        pass
    return out


def read(text):
    """Return (values, source); source is 'text' when a block was read, else ''."""
    values = normalise(extract(text))
    return (values, 'text') if values else ({}, '')


def apply(c, values, source):
    """Block values win over the generic PDF text hints."""
    for k, v in values.items():
        setattr(c, k, v)
    return source
