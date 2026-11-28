"""Generate directly addressable, static Etatograf pages, feeds and search sitemap."""
import argparse
import json
import os
import re
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from etatograf.features import distribution, events, evidence, jobs, monthly_layoffs, pay, places, wage_history
from etatograf.source_data import load

ROOT = Path(__file__).resolve().parent
ORIGIN = "https://etatograf.pl"
SECTIONS = {
    "firmy": ("Firmy i zdarzenia", "/firmy/"),
    "okolica": ("Moja okolica", "/rynek-pracy/"),
    "zarobki": ("Zarobki", "/zarobki/"),
    "zawody": ("Zawody i AI", "/zawody/"),
    "dane": ("Źródła i statystyki", "/serwis/"),
    "serwis": ("Dla czytelników i mediów", "/serwis/"),
}
# Each entry is a section of a directory, followed by its page families.
DIRECTORIES = {
    "/zdarzenia/": ("Wszystkie zdarzenia", "Ogłoszenia i aktualizacje dotyczące zatrudnienia w firmach. Wybierz zdarzenie, by sprawdzić datę, status i źródła.", "firmy", [
        ("Rejestry", ["/zwolnienia/", "/nowe-miejsca-pracy/"]), ("Karty zdarzeń", ["/zdarzenia/"])]),
    "/zaklady/": ("Zakłady pracy", "Wybierz lokalizację, aby sprawdzić decyzje firm dotyczące konkretnego zakładu.", "firmy", [
        ("Lokalizacje", ["/zaklady/"])]),
    "/branze/": ("Branże", "Sprawdź firmy, zakłady i udokumentowane zmiany zatrudnienia w wybranej branży.", "firmy", [
        ("Branże w rejestrze", ["/branze/"])]),
    "/firmy/": ("Firmy i zdarzenia", "Znajdź pracodawcę, sprawdź ogłoszone zmiany i dokumenty dotyczące właściciela.", "firmy", [
        ("Zwolnienia i inwestycje", ["/zwolnienia/", "/nowe-miejsca-pracy/"]),
        ("Firmy i właściciele", ["/firmy/", "/kapital/"]),
        ("Zakłady i branże", ["/zaklady/", "/branze/"]),
        ("Decyzje firm", ["/zdarzenia/"])]),
    "/rynek-pracy/": ("Rynek pracy w okolicy", "Wybierz powiat, województwo lub gminę. Sprawdź sytuację na rynku pracy, wynagrodzenia i dojazdy.", "okolica", [
        ("Powiaty", ["/rynek-pracy/powiat/"]), ("Gminy i dojazdy", ["/rynek-pracy/gmina/", "/zarobki/gmina/"]),
        ("Województwa", ["/rynek-pracy/wojewodztwo/"]), ("Porównania", ["/porownaj/", "/europa/"]),
        ("Raporty urzędów", ["/raporty-urzedow/"])]),
    "/zarobki/": ("Zarobki w Polsce", "Porównaj stawki pracodawców, płace mieszkańców gmin i tabele wynagrodzeń w sektorze publicznym.", "zarobki", [
        ("Pracodawcy i porównania", ["/zarobki/porownania/", "/firmy/*/zarobki/"]),
        ("Zarobki w gminach", ["/zarobki/gminy/", "/zarobki/gmina/"]), ("Sektor publiczny", ["/budzetowka/"]),
        ("Wynagrodzenia według zawodu", ["/zarobki/"])]),
    "/serwis/": ("Dla czytelników i mediów", "Obserwuj zmiany, pobierz raport albo przekaż redakcji źródło.", "serwis", [
        ("Alerty, zgłoszenia i materiały", ["/alerty/", "/zglos/", "/dla-mediow/"]),
        ("Źródła i metodologia", ["/zrodla/", "/metodologia/"]),
        ("Raporty tygodniowe", ["/raporty/tydzien/"]), ("Raporty urzędów", ["/raporty-urzedow/"])]),
}


def html_link(path, label):
    return f'<a href="{escape(path, quote=True)}">{escape(label)}</a>'


def municipal_wages(data, history_panel):
    rows = data["municipalities"]
    initial = next(r for r in rows if r[0] == "1061011")
    source = data["source_url"]
    title = "Ile zarabia się w Twojej gminie?"
    ratios = (("Miejsce zamieszkania", 3, 4), ("Siedziba pracodawcy", 5, 6))

    def amount(value):
        return "Brak opublikowanej wartości" if value is None else f"{value:,.2f} zł".replace(",", " ").replace(".", ",")

    table = "".join(f"<tr><th scope=\"row\">{label}</th><td>{amount(initial[mean])}</td><td>{amount(initial[median])}</td></tr>"
                    for label, mean, median in ratios)
    body = f'''<p>Maj 2026 · {len(rows)} gmin. Wybierz gminę, aby porównać wynagrodzenia osób mieszkających na jej terenie z wynagrodzeniami pracowników zatrudnionych przez pracodawców mających tam siedzibę.</p>
    <div data-wage-picker hidden><label>Szukaj gminy po nazwie lub kodzie TERYT <input type="search" id="wage-query" placeholder="Np. Piaseczno lub 1418043" autocomplete="off"></label>
    <label>Wybierz gminę <select id="wage-place"></select></label><p role="status" id="wage-count"></p></div>
    <h2 id="wage-title">{escape(initial[1])}</h2><p id="wage-area">Województwo łódzkie · TERYT {initial[0]}</p>
    <div class="table-scroll"><table><caption>Miesięczne wynagrodzenie brutto w maju 2026 r.</caption><thead><tr><th>Ujęcie geograficzne</th><th>Średnia</th><th>Mediana</th></tr></thead><tbody id="wage-values">{table}</tbody></table></div>
    <p>Mediana dzieli osoby w badanej grupie na dwie równe części. Średnia uwzględnia wysokość wszystkich wynagrodzeń. Siedziba podmiotu może znajdować się w innej gminie niż zakład, w którym wykonuje się pracę.</p>
    <p><a href="/zarobki/gmina/lodz/">Zobacz dane i definicje dla Łodzi</a> · <a href="/eksport/place-gminy.json" download>Pobierz dane wszystkich gmin (JSON)</a></p>
    {history_panel}<script defer src="/wage-history.js?v=1"></script><script defer src="/gmina-wages.js?v=3"></script>'''
    return dict(path="/zarobki/gminy/", title=title, description="Sprawdź miesięczną historię płac w swojej gminie według GUS. Porównaj wynagrodzenia mieszkańców i pracowników według siedziby pracodawcy.", section="zarobki", body=body,
                sources=[("GUS · Rozkład wynagrodzeń w gospodarce narodowej w maju 2026 r., tablice terytorialne", source)])


def matches(path, prefix):
    if "*" in prefix:
        return re.fullmatch(prefix.replace("*", "[^/]+"), path) is not None
    return path.startswith(prefix)


def directory_pages(records):
    output = []
    for path, (title, desc, section, group_defs) in DIRECTORIES.items():
        if any(row["path"] == path for row in records):
            continue
        seen = {path}
        parts = ['<label hidden>Szukaj na liście <input data-portal-search type="search" placeholder="Nazwa lub miejscowość"></label>']
        for heading, prefixes in group_defs:
            filtered = [r for r in records + output if r["path"] not in seen and any(matches(r["path"], p) for p in prefixes)]
            if not filtered:
                continue
            filtered.sort(key=lambda r: (r["path"].count("/"), r["title"].casefold()))
            seen.update(r["path"] for r in filtered)
            links = "".join(html_link(r["path"], r["title"]) for r in filtered)
            parts.append(f'<section class="directory-group"><h2>{escape(heading)}</h2><div class="directory-list">{links}</div></section>')
        parts.append('<p hidden data-portal-search-empty role="status">Brak wyników dla podanej nazwy.</p><script defer src="/portal-search.js"></script>')
        output.append(dict(path=path, title=title, description=desc, body="".join(parts), section=section))
    return output


def connect_company_pages(records):
    """Keep each company's event history, pay and ownership within one click."""
    groups = {}
    for row in records:
        match = re.fullmatch(r"(/firmy/[^/]+/)(?:zarobki/|wlasciciel/)?", row["path"])
        if match:
            groups.setdefault(match[1], []).append(row)
    for path, group in groups.items():
        profile = next((r for r in group if r["path"] == path), None)
        if not profile:
            name = group[0]["title"].split(" – ")[0].split(" · ")[0]
            if " – " not in group[0]["title"]:
                owner = next((r for r in group if r["path"].endswith("/wlasciciel/")), None)
                name = owner["title"].split(" – ")[0] if owner else name
            profile = dict(path=path, title=name, description=f"Informacje o firmie {name} i dokumenty źródłowe.", section="firmy", body="")
            records.append(profile)
            group.append(profile)
        if len(group) > 1:
            for row in group:
                links = "".join("<li>" + html_link(other["path"], other["title"]) + "</li>" for other in group if other is not row)
                row["body"] += '<section><h2>Więcej o firmie</h2><ul class="link-list">' + links + '</ul></section>'


def monthly_feed_link():
    return (f'<link rel="alternate" type="application/rss+xml" title="{monthly_layoffs.RSS_TITLE}"'
            f' href="{monthly_layoffs.RSS}">')


def replace_home_fragment(home, name, value):
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: start + value + end, home, count=1, flags=re.S)


def main_feed_with_latest_report(main_feed, monthly_feed):
    latest = ET.fromstring(monthly_feed).find("channel/item")
    if latest is None:
        return main_feed
    root = ET.fromstring(main_feed)
    channel = root.find("channel")
    original = channel.findall("item")
    for item in original:
        channel.remove(item)
    items = sorted([*original, latest],
                   key=lambda item: (parsedate_to_datetime(item.findtext("pubDate")), item is latest), reverse=True)
    build_date = channel.find("lastBuildDate")
    if build_date is None:
        build_date = ET.SubElement(channel, "lastBuildDate")
    build_date.text = items[0].findtext("pubDate")
    channel.extend(items)
    return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"


def page_shell(record, footer, consent, header, has_monthly_reports=False):
    path = record["path"]
    title = record["title"]
    desc = record["description"]
    body = record["body"].lstrip().removeprefix(f'<p class="lead">{escape(desc)}</p>')
    label, hub = SECTIONS[record["section"]]
    crumbs = html_link("/", "Etatograf")
    if path != hub:
        crumbs += '<span aria-hidden="true">/</span>' + html_link(hub, label)
    nav_path = "/zwolnienia/" if path.startswith("/zwolnienia/") else hub
    nav = header.replace(f'<a href="{nav_path}">', f'<a href="{nav_path}" aria-current="page">', 1)
    article_metadata = ""
    og_type = "website"
    if "published" in record:
        og_type = "article"
        article_url = ORIGIN + path
        metadata = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "description": desc,
            "datePublished": record["published"],
            "dateModified": record["lastmod"],
            "mainEntityOfPage": article_url,
            "url": article_url,
            "author": {"@type": "Organization", "name": "Etatograf", "url": ORIGIN + "/"},
        }
        structured = json.dumps(metadata, ensure_ascii=False).replace("<", "\\u003c")
        article_metadata = f'<script type="application/ld+json">{structured}</script>'
    sources = record.get("sources", [])
    source_html = ""
    if sources:
        links = []
        for name, url in sources:
            if urlsplit(url).scheme not in {"https", "http"}:
                raise ValueError(f"Invalid source at {path}: {url}")
            links.append("<li>" + html_link(url, name) + "</li>")
        source_html = '<aside class="portal-sources" aria-label="Źródła"><h2>Źródła</h2><ul>' + "".join(links) + "</ul></aside>"
    return f'''<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Etatograf</title><meta name="description" content="{escape(desc, quote=True)}">
<link rel="canonical" href="{ORIGIN}{path}"><meta name="theme-color" content="#f8f7f0">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{escape(desc, quote=True)}"><meta property="og:url" content="{ORIGIN}{path}">
<link rel="alternate" type="application/rss+xml" title="Etatograf – nowe zdarzenia" href="/rss.xml">
{monthly_feed_link() if has_monthly_reports else ""}{article_metadata}
<link rel="icon" type="image/svg+xml" href="/assets/logo.svg"><link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/portal.css"></head>
<body class="portal-page"><a class="skip" href="#content">Przejdź do treści</a>{nav}
<main class="wrap portal-main" id="content"><nav class="portal-breadcrumb" aria-label="Ścieżka nawigacji">{crumbs}</nav>
<div class="portal-title"><h1>{escape(title)}</h1><p>{escape(desc)}</p></div>
<article class="portal-body">{body}</article>{source_html}</main>
{footer}{consent}<script defer src="/analytics.js"></script></body></html>'''


def safe_file(name):
    if not name.startswith("/") or name.startswith("//") or any(v in name for v in ("..", "\\", "?", "#")):
        raise ValueError(f"Invalid output path: {name}")
    return PurePosixPath(name[1:]) / "index.html" if name.endswith("/") else PurePosixPath(name[1:])


def render(public):
    records = events.pages() + places.pages() + pay.pages() + jobs.pages() + evidence.pages()
    wages = load("portal-wages-gus")
    archive = public / "eksport/historia-plac"
    months = json.loads((archive / "index.json").read_text())["months"]
    city_pages = {f"/zarobki/gmina/{slug}/": city for slug, city in places.CITIES.items()}
    for row in records:
        if row["path"] in city_pages:
            name, code = city_pages[row["path"]]
            row["body"] += wage_history.panel(archive, months, code, name) + '<script defer src="/wage-history.js?v=1"></script>'
            row["body"] += '<p><a href="/zarobki/gminy/">Sprawdź średnią i medianę w innej gminie</a></p>'
    records.append(municipal_wages(wages, wage_history.panel(archive, months, "1061011", "Łódź")))
    items = events.feed_items()
    records += distribution.pages(items)
    layoffs = monthly_layoffs.LayoffArchive(public)
    monthly_pages = layoffs.pages()
    teaser = layoffs.teaser()
    if monthly_pages:
        records += monthly_pages
        layoffs_page = next(row for row in records if row["path"] == "/zwolnienia/")
        layoffs_page["body"] = teaser + layoffs_page["body"]
    connect_company_pages(records)
    records += directory_pages(records)
    home = (public / "index.html").read_text()
    def fragment(tag, start=""):
        return re.search(f"<{tag}{start}[^>]*>.*?</{tag}>", home, flags=re.S).group(0)
    nav = fragment("header").replace('src="assets/', 'src="/assets/').replace('href="#mapa"', 'href="/#mapa"')
    footer = fragment("footer")
    consent = fragment("section", ' id="analytics-consent"')
    output = {}
    for row in records:
        path = row["path"]
        if path == "/" or not path.endswith("/") or path in output or not row["body"].strip():
            raise ValueError(f"Page is empty, invalid or duplicated: {path}")
        output[path] = page_shell(row, footer, consent, nav, bool(monthly_pages))
    for path, value in distribution.assets(items).items():
        if path in output or path.endswith("/"):
            raise ValueError(f"Invalid asset: {path}")
        output[path] = value
    if monthly_pages:
        monthly_feed = layoffs.rss(monthly_pages, ORIGIN)
        output[monthly_layoffs.RSS] = monthly_feed
        output["/rss.xml"] = main_feed_with_latest_report(output["/rss.xml"], monthly_feed)
    updated_home = replace_home_fragment(home, "monthly-reports", teaser)
    updated_home = replace_home_fragment(updated_home, "monthly-feed", monthly_feed_link() if monthly_pages else "")
    if updated_home != home:
        output["/index.html"] = updated_home
    atlas_links = {str(item["atlas_id"]): item["path"] for item in items if item.get("atlas_id")}
    output["/atlas-links.js"] = "window.ETATOGRAF_LINKS=" + json.dumps(atlas_links, ensure_ascii=True).replace("<", "\\u003c") + ";\n"
    output["/eksport/place-gminy.json"] = json.dumps(wages, ensure_ascii=False, separators=(",", ":"))
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    by_path = {row["path"]: row for row in records}
    for path in ["/"] + sorted(by_path):
        entry = ET.SubElement(sitemap, "url")
        ET.SubElement(entry, "loc").text = ORIGIN + path
        lastmod = by_path.get(path, {}).get("lastmod")
        if lastmod:
            ET.SubElement(entry, "lastmod").text = lastmod
    output["/sitemap.xml"] = ET.tostring(sitemap, encoding="unicode", xml_declaration=True)
    return {str(safe_file(path)): data for path, data in output.items()}


def build(public, manifest):
    """The manifest owns generated files only. Hand-edited routes and assets stay independent."""
    files = render(public)
    old = set(json.loads(manifest.read_text())) if manifest.exists() else set()
    with TemporaryDirectory(prefix=".etatograf-build-", dir=public) as tmp:
        staging = Path(tmp)
        for path, content in files.items():
            dest = staging / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
        for path in files:
            dest = public / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staging / path, dest)
        for path in old - files.keys() - {"index.html"}:
            target = (public / path).resolve()
            if target.is_relative_to(public.resolve()) and target.is_file():
                target.unlink()
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(sorted(files.keys() - {"index.html"}), ensure_ascii=False, indent=2) + "\n")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, default=ROOT / "public")
    parser.add_argument("--manifest", type=Path, default=ROOT / "etatograf/portal-files.json")
    args = parser.parse_args()
    print(f"Generated {len(build(args.public, args.manifest))} pages and assets.")
