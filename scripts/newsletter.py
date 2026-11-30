#!/usr/bin/env python3
"""Werkzeug für den Newsletter "Keep Calm & Learn On".

termine
    Gibt die kommenden Termine als Markdown-Liste aus, im Format des
    Abschnitts "## Termine" (Datum, Link, Hashtag). Zum Einfügen in den Beitrag.

        python3 scripts/newsletter.py termine

html <beitrag.md>
    Macht aus einem Blogbeitrag eine HTML-Datei für den LinkedIn-Newsletter und
    den Newsletter bei Ionos: Cover-Bild oben, Text ohne Front Matter, alle
    Links und Bilder mit voller Adresse (https://cogneon.de/...), schlichtes,
    E-Mail-taugliches HTML. Ergebnis: newsletter-export/<slug>.html

        python3 scripts/newsletter.py html docs/blog/posts/2026/mein-newsletter.md

    LinkedIn: Datei im Browser öffnen, alles markieren, kopieren, einfügen.
    Ionos:    Datei im Editor öffnen und den Quelltext in den HTML-Baustein kopieren.
    Bilder erscheinen erst, wenn der Beitrag gemergt und veröffentlicht ist.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASIS = "https://cogneon.de/"
ORANGE = "#ff6600"


def termine(root: Path, heute: dt.date) -> str:
    zeilen = []
    for e in build_data.all_events(root):
        if e["ende"].date() < heute:
            continue
        meta = build_data.frontmatter(root / "docs" / "event" / f"{e['slug']}.md")
        tag = f" (#{meta['hashtag']})" if meta.get("hashtag") else ""
        zusatz = ", hybrid" if e.get("hybrid") else (", online" if e.get("online") and not e.get("ort") else "")
        zeilen.append(f"- **{e['datum']}** – [{e['titel']}](/{e['url']}){zusatz}{tag}")
    return "\n".join(zeilen)


def absolut(adresse: str, quelle: Path, docs: Path) -> str:
    """Adresse aus dem Markdown -> volle Adresse auf cogneon.de."""
    if re.match(r"^(https?:|mailto:|tel:|#)", adresse):
        return adresse
    pfad, _, anker = adresse.partition("#")
    if pfad.endswith(".md"):  # Link auf eine andere Markdown-Datei
        ziel = (quelle.parent / pfad).resolve()
        try:
            rel = ziel.relative_to(docs.resolve()).with_suffix("")
        except ValueError:
            rel = Path(pfad).with_suffix("")
        teile = [t for t in rel.parts if t != "index"]
        pfad = "/".join(teile) + "/" if teile else ""
    pfad = re.sub(r"^(\.\./|\./)+", "", pfad).lstrip("/")
    return BASIS + pfad + (f"#{anker}" if anker else "")


def html_export(datei: Path, root: Path) -> Path:
    import markdown

    docs = root / "docs"
    meta = build_data.frontmatter(datei)
    text = datei.read_text(encoding="utf-8")
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    text = re.sub(r"^# .*\n", "", text.lstrip(), count=1)          # Titel kommt aus dem Front Matter
    text = text.replace("<!-- more -->", "")
    text = re.sub(r"\{\s*\.[^}]*\}", "", text)                      # { .cg-button } u.ä.
    inhalt = markdown.markdown(text, extensions=["extra", "sane_lists"])

    def ersetze(m: re.Match) -> str:
        return f'{m.group(1)}="{absolut(html.unescape(m.group(2)), datei, docs)}"'
    inhalt = re.sub(r'\b(href|src)="([^"]*)"', ersetze, inhalt)
    # E-Mail-Programme ignorieren <style> oft: wichtige Angaben direkt an die Elemente.
    inhalt = inhalt.replace("<img ", '<img style="max-width:100%;height:auto;display:block;margin:12px 0" ')
    inhalt = inhalt.replace("<a ", f'<a style="color:{ORANGE}" ')
    inhalt = inhalt.replace("<h2>", '<h2 style="font-size:20px;margin:28px 0 8px">')

    titel = str(meta.get("title") or datei.stem)
    created = meta.get("date", {}).get("created") if isinstance(meta.get("date"), dict) else meta.get("date")
    tag = build_data.as_date(created)
    slug = meta.get("slug") or datei.stem
    beitrag = f"{BASIS}{tag:%Y/%m/%d}/{slug}/" if tag else BASIS + "blog/"
    cover = absolut(str(meta.get("bild") or ""), datei, docs) if meta.get("bild") else ""
    seite = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>{html.escape(titel)}</title>
</head>
<body style="margin:0;padding:24px;background:#f4f4f4">
<div style="max-width:640px;margin:0 auto;background:#ffffff;padding:24px;font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.55;color:#231f20">
{f'<a href="{beitrag}"><img src="{cover}" alt="{html.escape(str(meta.get("bild_alt") or "Keep Calm & Learn On"))}" style="max-width:100%;height:auto;display:block;margin:0 0 16px"></a>' if cover else ""}
<h1 style="font-size:26px;line-height:1.25;margin:0 0 16px">{html.escape(titel)}</h1>
{inhalt}
<p style="font-size:13px;color:#777777;margin-top:32px">Diesen Newsletter gibt es auch <a style="color:{ORANGE}" href="{beitrag}">im Blog auf cogneon.de</a>, dort könnt ihr ihn auch kommentieren.</p>
</div>
</body>
</html>
"""
    ziel = root / "newsletter-export" / f"{slug}.html"
    ziel.parent.mkdir(exist_ok=True)
    ziel.write_text(seite, encoding="utf-8")
    return ziel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("aktion", choices=["termine", "html"])
    ap.add_argument("datei", nargs="?", type=Path, help="Beitrag (nur für html)")
    ap.add_argument("--heute", help="Stichtag JJJJ-MM-TT (Standard: heute)")
    ap.add_argument("--oeffnen", action="store_true", help="HTML danach im Browser öffnen")
    args = ap.parse_args(argv)
    if args.aktion == "termine":
        heute = build_data.as_date(args.heute) if args.heute else build_data.stichtag()
        print(termine(ROOT, heute))
        return 0
    if not args.datei or not args.datei.exists():
        print("Bitte den Beitrag angeben, z.B. docs/blog/posts/2026/mein-newsletter.md", file=sys.stderr)
        return 1
    ziel = html_export(args.datei.resolve(), ROOT)
    print(f"{ziel.relative_to(ROOT)} geschrieben")
    if args.oeffnen:
        import webbrowser
        webbrowser.open(ziel.as_uri())
    for adresse in re.findall(r'(?:href|src)="([^"]+)"', ziel.read_text(encoding="utf-8")):
        if "newsletter.cogneon.de/i/" in adresse or "email-marketing.ionos.de" in adresse:
            print(f"Hinweis: Tracking-Link aus einem alten Newsletter: {adresse}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
