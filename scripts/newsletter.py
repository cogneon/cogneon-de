#!/usr/bin/env python3
"""Werkzeug für den Newsletter "Keep Calm & Learn On".

Ohne Angaben: gibt die kommenden Termine als Markdown-Liste aus, im Format des
Abschnitts "## Termine" (Datum, Link, hybrid/online, Hashtag).

    python3 scripts/newsletter.py

Mit --neu: legt einen neuen Newsletter aus .frontmatter/templates/newsletter.md
an, mit Titel, Datum, Adresse und der aktuellen Terminliste, im Jahresordner
unter docs/blog/posts/.

    python3 scripts/newsletter.py --neu "Titel des Newsletters" --datum 2026-12-08
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import unicodedata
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


def adresse(titel: str) -> str:
    """Titel -> Adresse (slug) wie bei WordPress: klein, Umlaute ausgeschrieben."""
    t = titel.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("&", " und ")):
        t = t.replace(a, b)
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:80].rstrip("-")


def neu(root: Path, titel: str, datum: dt.date) -> Path:
    vorlage = (root / ".frontmatter" / "templates" / "newsletter.md").read_text(encoding="utf-8")
    slug = adresse(titel)
    ziel = root / "docs" / "blog" / "posts" / f"{datum:%Y}" / f"{slug}.md"
    if ziel.exists():
        raise SystemExit(f"{ziel.relative_to(root)} gibt es schon.")
    import json
    text = vorlage.replace("title: Titel des Newsletters", f"title: {json.dumps(titel, ensure_ascii=False)}", 1)
    text = text.replace("# Titel des Newsletters", f"# {titel}", 1)
    text = re.sub(r"created: '\d{4}-\d{2}-\d{2}'", f"created: '{datum:%Y-%m-%d}'\nslug: {slug}", text, count=1)
    text = re.sub(r"<!-- Liste einfügen:.*?-->", termine(root, datum) or "Zurzeit keine Termine.", text, flags=re.S)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    return ziel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--heute", help="Stichtag JJJJ-MM-TT (Standard: heute)")
    ap.add_argument("--neu", metavar="TITEL", help="neuen Newsletter mit diesem Titel anlegen")
    ap.add_argument("--datum", help="Versanddatum JJJJ-MM-TT (Standard: heute)")
    args = ap.parse_args(argv)
    heute = build_data.as_date(args.heute) if args.heute else build_data.stichtag()
    if args.neu:
        datum = build_data.as_date(args.datum) if args.datum else heute
        ziel = neu(ROOT, args.neu.strip(), datum)
        print(ziel.relative_to(ROOT))
        return 0
    print(termine(ROOT, heute))
    return 0


if __name__ == "__main__":
    sys.exit(main())
