#!/usr/bin/env python3
"""Audit every root .html page for broken internal links and missing local assets.

Crawls all *.html in the repo root, extracts href= and src= targets, resolves
relative/absolute-self links to a file on disk, and reports any that are missing.
External links (http, mailto, tel, data:, #fragments, javascript:) are ignored.

Read-only: prints a report, changes nothing. Run from anywhere.
"""
import os, re, glob, sys
from collections import defaultdict
from urllib.parse import urlsplit, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SELF_PREFIXES = (
    "https://sinhaankur.github.io/bharat/",
    "https://sinhaankur.github.io/bharat",
)

ATTR_RE = re.compile(r'\b(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
SRCSET_RE = re.compile(r'\bsrcset\s*=\s*["\']([^"\']+)["\']', re.I)

SKIP_SCHEMES = ("http://", "https://", "//", "mailto:", "tel:", "data:",
                "javascript:", "blob:", "#")


def is_external(u):
    lu = u.strip().lower()
    if lu.startswith(SELF_PREFIXES[0].lower()) or lu.rstrip("/").lower() == SELF_PREFIXES[1].lower():
        return False  # self-url, treat as internal
    return lu.startswith(SKIP_SCHEMES)


def to_local(u):
    """Map a raw attribute value to a repo-relative filesystem path, or None to skip."""
    u = u.strip()
    # normalise self absolute urls to relative
    for p in SELF_PREFIXES:
        if u.lower().startswith(p.lower()):
            u = u[len(p):]
            break
    if not u or u.startswith("#"):
        return None
    if is_external(u):
        return None
    # strip query / fragment
    path = urlsplit(u).path
    path = unquote(path)
    if not path:
        return None
    if path.startswith("/"):
        path = path.lstrip("/")
    if path.startswith("./"):
        path = path[2:]
    # directory link -> index.html
    if path.endswith("/") or path == "":
        path = path + "index.html"
    return path


def exists(path):
    if os.path.isfile(path):
        return True
    # directory with index.html
    if os.path.isdir(path) and os.path.isfile(os.path.join(path, "index.html")):
        return True
    return False


def main():
    pages = sorted(glob.glob("*.html"))
    broken = defaultdict(list)       # page -> [missing targets]
    missing_target_pages = defaultdict(set)  # target -> {pages referencing it}
    total_links = 0

    for page in pages:
        txt = open(page, encoding="utf-8", errors="ignore").read()
        raw = ATTR_RE.findall(txt)
        for m in SRCSET_RE.findall(txt):
            for part in m.split(","):
                raw.append(part.strip().split(" ")[0])
        seen = set()
        for u in raw:
            local = to_local(u)
            if local is None:
                continue
            total_links += 1
            if local in seen:
                continue
            seen.add(local)
            if not exists(local):
                broken[page].append(local)
                missing_target_pages[local].add(page)

    print(f"Scanned {len(pages)} root pages, {total_links} internal link(s).\n")
    if not broken:
        print("No broken internal links. ✓")
        return

    print(f"=== {len(broken)} page(s) with broken links ===")
    for page in sorted(broken):
        tgts = sorted(set(broken[page]))
        print(f"\n{page}  ({len(tgts)} broken):")
        for t in tgts:
            print(f"    → {t}")

    print(f"\n=== {len(missing_target_pages)} distinct missing target(s), by frequency ===")
    for tgt, pgs in sorted(missing_target_pages.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len(pgs):4d}×  {tgt}")


if __name__ == "__main__":
    main()
