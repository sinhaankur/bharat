#!/usr/bin/env python3
"""Add a real "People" (Census) section to every state-*.html page.

The thin state/UT pages render as a hero + "gap" chips even though real Census
2011 population data for them sits unused in district-pop.json (keyed
states -> STATE NAME -> {District: {population, male, female, literate,
households, ...}}). This aggregates each state's districts and injects a
"People" section — matching Kerala's `section.b > .tiles > .tile` house markup —
with the numbers that actually exist. No fabrication: a state with no data entry
is skipped and keeps its honest gap.

Honest about the source: literacy is age 7+, figures are Census 2011 — stated in
the section note. Idempotent: re-running replaces the existing People block
(marked with <!--people-start-->…<!--people-end-->) rather than duplicating.

Run from the repo root.
"""
import os, re, glob, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

POP = json.load(open("district-pop.json"))["states"]

# normalise data keys for matching (strip, upper, collapse spaces, drop punctuation)
def norm(s):
    s = s.upper().replace("&", "AND")
    s = re.sub(r"[^A-Z0-9]+", " ", s).strip()
    s = re.sub(r"\s+", " ", s)
    return s

DATA_BY_NORM = {norm(k): k for k in POP}

# map a state-*.html slug -> the display name we'll match against the data
def slug_to_name(slug):
    name = slug.replace("state-", "").replace(".html", "")
    name = name.replace("-", " ")
    return name

# a few explicit aliases where slug != data key wording.
# A list value means "sum these data keys into one page" (merged UTs, renamed states).
ALIAS = {
    "delhi": "NCT OF DELHI",
    "jammu kashmir": "JAMMU AND KASHMIR",
    "andaman nicobar": "ANDAMAN AND NICOBAR ISLANDS",
    "odisha": "ORISSA",                       # renamed 2011
    "puducherry": "PONDICHERRY",              # renamed 2006
    "dadra and nagar haveli and daman and diu":  # merged UT (2020)
        ["DADRA AND NAGAR HAVELI", "DAMAN AND DIU"],
}


def resolve_key(slug):
    """Return a data key, a list of data keys to sum, or None."""
    name = slug_to_name(slug)
    alias = ALIAS.get(name)
    if isinstance(alias, list):
        keys = [DATA_BY_NORM.get(norm(a)) for a in alias]
        keys = [k for k in keys if k]
        return keys or None
    n = norm(alias or name)
    if n in DATA_BY_NORM:
        return DATA_BY_NORM[n]
    # try partial: slug words all present in a data key
    words = set(n.split())
    for dn, orig in DATA_BY_NORM.items():
        if words and words <= set(dn.split()):
            return orig
    return None


def aggregate(state_key):
    """Sum a state's (or several states') districts. Returns dict or None."""
    keys = state_key if isinstance(state_key, list) else [state_key]
    tot = dict(population=0, male=0, female=0, literate=0, households=0,
               rural_hh=0, urban_hh=0)
    n = 0
    for sk in keys:
        for dname, d in POP[sk].items():
            if not isinstance(d, dict) or "population" not in d:
                continue
            n += 1
            for k in tot:
                v = d.get(k)
                if isinstance(v, (int, float)):
                    tot[k] += v
    if n == 0 or tot["population"] == 0:
        return None
    tot["_districts"] = n
    return tot


def fmt(n):
    return f"{n:,}"


def pop_unit(n):
    """Human Indian unit: crore for >=1cr, else lakh. Returns (display, data-n, label)."""
    if n >= 1e7:
        v = round(n / 1e7, 2)
        return f"{v}", v, "crore people (Census 2011)"
    v = round(n / 1e5, 1)
    return f"{v}", v, "lakh people (Census 2011)"


def build_section(name, t):
    pop = t["population"]
    male, female = t["male"], t["female"]
    lit = t["literate"]
    hh = t["households"]
    sex_ratio = round(female * 1000 / male) if male else None
    lit_rate = round(lit * 100 / pop, 1) if pop else None
    pop_disp, pop_dn, pop_label = pop_unit(pop)

    def tile(val, label, dn=None):
        dn = dn if dn is not None else val
        return (f'<div class="tile" data-r><b data-n={dn}>{val}</b>'
                f'<span>{label}</span></div>')

    tiles = [
        tile(pop_disp, pop_label, dn=pop_dn),
        tile(f"{sex_ratio}" if sex_ratio else "—",
             "women per 1,000 men", dn=sex_ratio or 0),
        tile(f"{lit_rate}%" if lit_rate else "—",
             "literate, age 7+", dn=lit_rate or 0),
        tile(f"{fmt(hh)}", "households", dn=hh),
    ]
    dist_note = (f'{t["_districts"]} districts summed' if t["_districts"] > 1
                 else "single district")
    return (
        "<!--people-start-->"
        '<section class="b"><div class="wrap">'
        '<h2 data-r>The <em>people</em></h2>'
        f'<div class="tiles">{"".join(tiles)}</div>'
        f'<p class="note" data-r>Census of India 2011 · {dist_note} · '
        "literacy counts persons aged 7 and above. "
        "Newer official totals may differ.</p>"
        "</div></section>"
        "<!--people-end-->"
    )


PEOPLE_RE = re.compile(r"<!--people-start-->.*?<!--people-end-->", re.S)
# inject right before the first existing <section class="b"> (the "money" block)
FIRST_SECTION_RE = re.compile(r'(<section class="b">)')


def main():
    pages = sorted(glob.glob("state-*.html"))
    added = skipped = updated = 0
    no_data = []
    for page in pages:
        key = resolve_key(page)
        if not key:
            no_data.append(page)
            skipped += 1
            continue
        tot = aggregate(key)
        if not tot:
            no_data.append(page)
            skipped += 1
            continue
        name = slug_to_name(page).title()
        block = build_section(name, tot)

        src = open(page, encoding="utf-8", errors="ignore").read()
        if PEOPLE_RE.search(src):
            out = PEOPLE_RE.sub(block, src)
            tag = "updated"
            updated += 1
        else:
            out, k = FIRST_SECTION_RE.subn(block + r"\1", src, count=1)
            if k == 0:
                # no money section; append before </main>
                out = src.replace("</main>", block + "</main>", 1)
            tag = "added"
            added += 1
        if out != src:
            open(page, "w", encoding="utf-8").write(out)
            print(f"  {tag:7s} {page}  ({key}, {tot['_districts']} dist, "
                  f"{tot['population']:,} people)")

    print(f"\nPeople section: {added} added, {updated} updated, {skipped} skipped.")
    if no_data:
        print("No Census data (kept honest gap):")
        for p in no_data:
            print(f"    {p}")


if __name__ == "__main__":
    main()
