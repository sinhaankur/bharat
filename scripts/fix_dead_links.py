#!/usr/bin/env python3
"""Rewrite dead Gen-1 link targets to their live Gen-2 successor pages.

Context: the atlas has two generations of pages co-existing in the repo root.
The old (Gen-1) pages — about.html, story.html, ancient-india.html, words.html,
languages.html, explore.html, feed.html, heritage-atlas.html, cave-walk.html,
money-map.html, state-*.html — still link to the OLD IA (ashoka.html,
deep-history.html, scripts.html, map.html, ...) which no longer exists. This
rewrites every such dead target to the nearest EXISTING live page, so the old
URLs keep working instead of 404-ing. The live/reachable site already has zero
broken links; this only touches the orphaned-but-served pages.

Each old name is mapped to the live page whose subject best covers it:
  story.html    — "How did we get here?"      (deep history, disasters, dynasties-in-edicts)
  words.html    — "how we speak, make, belong"(scripts, texts, craft, design systems)
  today.html    — "news, money and the map"   (governance, data, 3D/globe views, receipts)
  about.html    — the meta/about hub          (org, share, privacy)
  states.html   — the interactive state map

Idempotent: a target already pointing at its successor is left unchanged.
Run from the repo root. Only rewrites links whose resolved target file is missing.
"""
import os, re, sys, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SELF = "https://sinhaankur.github.io/bharat/"

# old target (no .html)  ->  live successor (with .html)
MAP = {
    # ---- story.html : how we got here (deep past, disasters, empire-in-edicts) ----
    "deep-history":   "story.html",
    "atrocities":     "story.html",
    "history":        "story.html",
    "terrain-3d":     "story.html",
    "flood-3d":       "story.html",
    "quake-tsunami":  "story.html",
    "timeline":       "story.html",
    "heritage-3d":    "temples.html",   # 3D heritage/temples -> the live 3D temples page
    "ashoka":         "story.html",
    # ---- words.html : how we speak, make and belong ----
    "scripts":            "words.html",
    "vedas":              "words.html",
    "journey":            "words.html",
    "library":            "words.html",
    "social-fabric":      "communities.html",  # "social fabric" -> the live communities page
    "indic-design-systems": "designsystem.html",
    "articles":           "words.html",
    # ---- today.html : news, money, map, governance, data, 3D/globe ----
    "command-chain":      "today.html",
    "mesh":               "today.html",
    "engines":            "today.html",
    "global":             "today.html",
    "geopolitical-chess": "today.html",
    "usa":                "today.html",
    "knowledge":          "today.html",
    "provenance":         "today.html",
    "references":         "today.html",
    "data":               "today.html",
    "hero":               "today.html",
    "atlas-3d":           "today.html",
    "india-3d":           "today.html",
    "globe-map":          "today.html",
    "map":                "states.html",   # the interactive state map
    # ---- about.html : meta / org / share / privacy ----
    "for-organisations":  "about.html",
    "share":              "about.html",
    "privacy-policy":     "about.html",
}

existing = set(os.listdir("."))


def resolve(fn):
    """True if a link's resolved root filename actually exists on disk."""
    fn = fn[2:] if fn.startswith("./") else fn
    if "/" in fn:
        return os.path.isfile(fn)
    return fn in existing


def rewrite_text(txt):
    changes = []

    def sub_one(old, new):
        nonlocal txt
        # relative:  href="old.html"  href='old.html'  href="./old.html"  (+ ?query / #frag)
        rel = re.compile(r'(href\s*=\s*["\'])(?:\./)?' + re.escape(old) + r'\.html((?:[?#][^"\']*)?["\'])')
        # absolute self-url
        ab = re.compile(r'(href\s*=\s*["\'])' + re.escape(SELF) + re.escape(old) + r'\.html((?:[?#][^"\']*)?["\'])')
        new_txt, n1 = rel.subn(r'\g<1>' + new + r'\g<2>', txt)
        new_txt, n2 = ab.subn(r'\g<1>' + SELF + new + r'\g<2>', new_txt)
        if n1 + n2:
            changes.append((old + ".html", new, n1 + n2))
            txt = new_txt

    for old, new in MAP.items():
        # only rewrite when the OLD target genuinely doesn't exist (safety)
        if (old + ".html") not in existing:
            sub_one(old, new)
    return txt, changes


def main():
    total = 0
    touched = 0
    for page in sorted(glob.glob("*.html")):
        src = open(page, encoding="utf-8", errors="ignore").read()
        out, changes = rewrite_text(src)
        if changes and out != src:
            open(page, "w", encoding="utf-8").write(out)
            touched += 1
            n = sum(c[2] for c in changes)
            total += n
            summary = ", ".join(f"{a}->{b}×{c}" for a, b, c in changes)
            print(f"{page}: {n} link(s)  [{summary}]")
    print(f"\nRewrote {total} link(s) across {touched} file(s).")


if __name__ == "__main__":
    main()
