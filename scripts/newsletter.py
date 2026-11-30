#!/usr/bin/env python3
"""Werkzeug für den Newsletter "Keep Calm & Learn On".

Gibt die kommenden Termine als Markdown-Liste aus, im Format des Abschnitts
"## Termine" (Datum, Link, hybrid/online, Hashtag). Zum Einfügen in den Beitrag.

    python3 scripts/newsletter.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def termine(root: Path, heute: dt.date) -> str:
    zeilen = []
    for e in build_data.all_events(root):
        if e["ende"].date() < heute:
            continue
        meta = build_data.frontmatter(root / "docs" / "event" / f"{e['slug']}.md")
        tag = f" (#{meta['hashtag']})" if meta.get("hashtag") else ""
        zusatz = ", hybrid" if e.get("hybrid") else (", online" if e.get("online") else "")
        zeilen.append(f"- **{e['datum']}** – [{e['titel']}](/{e['url']}){zusatz}{tag}")
    return "\n".join(zeilen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--heute", help="Stichtag JJJJ-MM-TT (Standard: heute)")
    args = ap.parse_args(argv)
    heute = build_data.as_date(args.heute) if args.heute else build_data.stichtag()
    print(termine(ROOT, heute))
    return 0


if __name__ == "__main__":
    sys.exit(main())
