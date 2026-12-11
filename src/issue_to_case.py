#!/usr/bin/env python3
"""
Turn an approved "New case" issue into a draft case in src/.

Used by .github/workflows/draft-case.yml. It reads the issue body (GitHub issue
form markdown) from $ISSUE_BODY and the number from $ISSUE_NUMBER, and writes:

  - a new entry in src/data/cases.json
  - the case text in src/i18n/en.json, plus the submitter's language if different

The draft is deliberately rough. A maintainer edits and translates it in the pull
request before anything is published. Can also be run by hand:

    ISSUE_BODY="$(cat issue.md)" ISSUE_NUMBER=12 python3 src/issue_to_case.py
"""
import datetime
import json
import os
import re
import sys
import unicodedata
from urllib.parse import urlparse

SRC = os.path.dirname(os.path.abspath(__file__))
LANG_CODES = ["nl", "en", "zh-Hans", "zh-Hant", "ja", "ko", "vi"]
TYPES = ["killing", "assault", "intimidation-vandalism", "stereotyping"]

# Issue form labels (see .github/ISSUE_TEMPLATE/new-case.yml) → field names.
FIELDS = {
    "Date": "date", "Country": "country", "Place": "place", "Type": "type",
    "What happened": "summary", "Victims": "victims", "Link to origin": "origin",
    "Police and court": "proceedings", "Sources": "sources", "Language of submission": "language",
}


def parse(body):
    out = {}
    for label, value in re.findall(r"^###\s+(.+?)\s*$\n(.*?)(?=^###\s|\Z)", body, re.M | re.S):
        key = FIELDS.get(label.strip())
        if key:
            value = value.strip()
            out[key] = "" if value == "_No response_" else value
    return out


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return "-".join(text.split("-")[:3]) or "unknown"


def load(path):
    with open(os.path.join(SRC, path), encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(os.path.join(SRC, path), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    body = os.environ.get("ISSUE_BODY", "")
    number = os.environ.get("ISSUE_NUMBER", "0")
    f = parse(body)
    missing = [k for k in ("date", "place", "summary", "sources") if not f.get(k)]
    if missing:
        sys.exit("Issue is missing required fields: " + ", ".join(missing))

    date = f["date"].strip()
    if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", date):
        sys.exit("Date must be YYYY-MM-DD, YYYY-MM or YYYY, got: " + date)

    country = f.get("country", "NL").strip().upper()[:2]
    if country not in ("NL", "BE", "LU"):
        country = "NL"
    case_type = f.get("type", "").strip().lower()
    if case_type not in TYPES:
        case_type = "assault"
    motive = "origin-link" if f.get("origin", "").strip().lower() == "origin-link" else "not-established"
    lang = f.get("language", "en").strip()
    if lang not in LANG_CODES:
        lang = "en"

    urls = []
    for u in re.findall(r"https?://\S+", f["sources"]):
        u = u.rstrip(").,;>]")
        if u not in urls:
            urls.append(u)
    if not urls:
        sys.exit("No source URLs found.")

    cases = load("data/cases.json")
    base = "%s-%s-%s" % (country.lower(), slug(f["place"]), date[:4])
    case_id, n = base, 2
    existing = {c["id"] for c in cases}
    while case_id in existing:
        case_id, n = "%s-%d" % (base, n), n + 1

    cases.append({
        "id": case_id,
        "date": date,
        "country": country,
        "type": case_type,
        "motive": motive,
        "reviewed": datetime.date.today().isoformat(),
        "sources": [{"name": "%s · TODO: headline · date" % urlparse(u).netloc.removeprefix("www."), "url": u} for u in urls],
    })
    save("data/cases.json", cases)

    refs = "".join("[%d]" % (i + 1) for i in range(len(urls)))
    text = {
        "title": "TODO: title (%s)" % f["place"],
        "place": f["place"],
        "setting": "",
        "victims": f.get("victims", ""),
        "dateNote": "",
        "summary": f["summary"],
        "events": [f["summary"] + " " + refs],
        "proceedings": (f.get("proceedings") or "No police or court outcome had been reported in the sources reviewed.") + " " + refs,
        "response": "",
        "_submitted": "Drafted from issue #%s" % number,
    }
    for code in {"en", lang}:
        d = load("i18n/%s.json" % code)
        d.setdefault("cases", {})[case_id] = dict(text)
        save("i18n/%s.json" % code, d)

    print("Drafted", case_id)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write("case_id=%s\n" % case_id)


if __name__ == "__main__":
    main()
