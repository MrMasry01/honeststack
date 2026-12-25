#!/usr/bin/env python3
"""Build docs/claim-lookup-data.json, the data file behind docs/claim-lookup.html.

Usage:
  python3 build_data.py REGISTER.xlsx ONHOLD.csv --register-date "19 May 2026" \
      --checked "25 December 2026" --out ../../docs/claim-lookup-data.json

REGISTER.xlsx  the "Great Britain nutrition and health claims register" spreadsheet from
               https://www.gov.uk/government/publications/great-britain-nutrition-and-health-claims-nhc-register
ONHOLD.csv     the DHSC "Article 13(1) on hold health claims" list, columns: sheet, substance,
               health relationship, claim wording, claim id. Source:
               https://www.gov.uk/government/publications/on-hold-health-claims-on-foods

The text is copied as published. The only clean-up is layout: HTML tags and entities, broken
Windows-1252 quotes, line breaks and runs of spaces. Needs openpyxl.
"""
import argparse, csv, html, json, os, re

import openpyxl

TAG = re.compile(r"</?(?:p|em|strong|b|i|u|br|sub|sup|span|div)\b[^<>]*>", re.I)
CP1252 = {"\x91": "\u2018", "\x92": "\u2019", "\x93": "\u201c", "\x94": "\u201d",
          "\x96": "\u2013", "\x97": "\u2014", "\x99": "\u2122"}
LINK = re.compile(r'^=HYPERLINK\("[^"]*"\s*,\s*"(.*)"\)$', re.S)


def clean(value):
    text = "" if value is None else str(value)
    link = LINK.match(text.strip())
    if link:
        text = link.group(1)
    for bad, good in CP1252.items():
        text = text.replace(bad, good)
    text = html.unescape(TAG.sub(" ", text)).replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return "" if text.lower() == "not applicable" else text


def table():
    items, seen = [], {}

    def add(text):
        if text not in seen:
            seen[text] = len(items)
            items.append(text)
        return seen[text]
    return items, add


def read_register(path):
    book = openpyxl.load_workbook(path, read_only=False)
    sheet = book["Health_claims"]
    rows = [[c for c in r[:9]] for r in sheet.iter_rows(values_only=True)]
    start = next(i for i, r in enumerate(rows) if r[0] == "Claim type") + 1
    conds, add_cond = table()
    regs, add_reg = table()
    types, add_type = table()
    out = []
    for r in rows[start:]:
        c = [clean(v) for v in r]
        if not any(c):
            continue
        if not c[2]:  # extra reference line belonging to the entry above
            assert c[5] and not any(c[:5]) and not any(c[6:]), r
            out[-1][8] = out[-1][8] + "; " + c[5]
            continue
        status = {"Authorised for use in Great Britain": 1,
                  "Authorised for use in Great Britain*": 2,
                  "Non-authorised": 0}[c[7]]
        kind = c[0].replace("Art. ", "Art.")
        out.append([c[1], c[2], add_cond(c[3]), c[4], status, add_type(kind), c[8], add_reg(c[6]), c[5]])
    nutrition = []
    seen_head = False
    for name, cond in ((clean(r[0]), clean(r[1])) for r in book["Nutrition_claims"].iter_rows(values_only=True, max_col=2)):
        if name == "Nutrition claim":
            seen_head = True
        elif seen_head and name:
            nutrition.append([name, cond])
    return out, nutrition, conds, regs, types


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("register")
    ap.add_argument("onhold")
    ap.add_argument("--register-date", required=True)
    ap.add_argument("--checked", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    health, nutrition, conds, regs, types = read_register(a.register)
    with open(a.onhold, encoding="utf-8-sig", newline="") as f:
        hold = [[clean(r["substance"]), clean(r["health_relationship_2008"]),
                 clean(r["claim_wording_2008"]), clean(r["claim_id"])] for r in csv.DictReader(f)]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aliases.json"), encoding="utf-8") as f:
        aliases = json.load(f)
    # An authorised entry is only ever shown for a name typed out in "authorised". A new register
    # version may add or rename entries: fail here until each one has been given its names by hand.
    names = {r[0] for r in health if r[4]}
    listed = set(aliases["authorised"])
    if names != listed:
        raise SystemExit("aliases.json 'authorised' is out of step with the register.\n"
                         "No names yet: %s\nNo longer on the register: %s" % (sorted(names - listed), sorted(listed - names)))
    counts = {"authorised": sum(1 for r in health if r[4]), "refused": sum(1 for r in health if not r[4]),
              "nutrition": len(nutrition), "onhold": len(hold)}
    data = {"registerDate": a.register_date, "checked": a.checked, "counts": counts,
            "conditions": conds, "regulations": regs, "types": types,
            "health": health, "nutrition": nutrition, "onhold": hold, "aliases": aliases}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(counts)


if __name__ == "__main__":
    main()
