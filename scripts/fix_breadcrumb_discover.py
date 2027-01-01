#!/usr/bin/env python3
"""Fix the breadcrumb vocabulary drift on state / money pages.

The top nav says "Places" and points at the live states.html map, but these
pages' breadcrumbs still say "Discover" and link to discover.html (an orphaned
Gen-1 page). This realigns the breadcrumb to match the nav:

  - breadcrumb link:  <a href="discover.html">Discover</a>
                   →  <a href="states.html">Places</a>
  - JSON-LD crumb:    "name": "Discover"   →   "name": "Places"
  - visible kick:     "Discover · State"   →   "Places · State"
                      "Discover · ..."     →   "Places · ..."

The nav label itself (data-i18n="discover">Places<) is already correct and is
NOT touched. Idempotent: only rewrites the exact drifted strings. Run from repo.
"""
import os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# (pattern, replacement) — each anchored enough to avoid touching the nav label.
SUBS = [
    # breadcrumb anchor: dead discover.html link -> live Places/states map
    (re.compile(r'<a href="discover\.html">Discover</a>'),
     '<a href="states.html">Places</a>'),
    # JSON-LD breadcrumb name
    (re.compile(r'("name":\s*)"Discover"'),
     r'\1"Places"'),
    # visible kick strip "Discover · X"  (the middot keeps it distinct from nav)
    (re.compile(r'Discover(\s·\s)'),
     r'Places\1'),
]


def main():
    files = sorted(set(glob.glob("*.html")))
    touched = 0
    total = 0
    for f in files:
        src = open(f, encoding="utf-8", errors="ignore").read()
        out = src
        n = 0
        for pat, repl in SUBS:
            out, k = pat.subn(repl, out)
            n += k
        if n and out != src:
            open(f, "w", encoding="utf-8").write(out)
            touched += 1
            total += n
            print(f"  {f}: {n} change(s)")
    print(f"\nRewrote {total} occurrence(s) across {touched} file(s).")


if __name__ == "__main__":
    main()
