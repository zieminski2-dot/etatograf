"""Identify newly published workbooks and revisions in the ministry's SPR1 catalogue."""
import argparse
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

CATALOG = "https://psz.praca.gov.pl/rynek-pracy/statystyki-i-analizy/bezrobocie-rejestrowane"
HEADERS = {"User-Agent": "Etatograf.pl/1.0 (public labour-market reports)"}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            self.anchor = (attrs.get("href", ""), [attrs.get("aria-label", ""), attrs.get("title", "")])

    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            self.links.append((self.anchor[0], " ".join(self.anchor[1])))
            self.anchor = None


def catalogue():
    with urlopen(Request(CATALOG, headers=HEADERS), timeout=50) as response:
        parser = Links()
        parser.feed(response.read().decode("utf-8"))
    releases = {}
    for href, label in parser.links:
        match = re.search(r"\bSPR1[-_ ]*(20\d\d)(?:[ _-]\d\d)?\.zip\b", label, re.I)
        url = urljoin(CATALOG, href)
        parts = urlsplit(url)
        if match and parts.scheme == "https" and parts.hostname == "psz.praca.gov.pl" and parts.path.startswith("/documents/"):
            releases[match[1]] = url
    if not releases:
        raise ValueError("No SPR1 archive links found on the official index")
    return releases


def fingerprint(url):
    try:
        with urlopen(Request(url, method="HEAD", headers=HEADERS), timeout=35) as response:
            headers = response.headers
            if headers.get("ETag") or headers.get("Last-Modified"):
                return [url, headers.get("ETag"), headers.get("Last-Modified"), headers.get("Content-Length")]
    except OSError:
        pass
    return None


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    active_year = datetime.now(ZoneInfo("Europe/Warsaw")).year
    sources = load(args.sources)
    years = sources["years"]
    for year, url in catalogue().items():
        if year not in years or int(year) >= active_year - 1:
            years[year] = url
    save(args.sources, sources)
    published = {p[:4] for p in load(args.index).get("periods", {})}
    state = load(args.state)
    selected = []
    for year, url in sorted(years.items()):
        missing = year not in published
        if args.all or missing or int(year) >= active_year - 1:
            stamp = fingerprint(url)
            if args.all or missing or not stamp or state.get(year) != stamp:
                selected.append(year)
                state[year] = stamp
    save(args.state, state)
    print(" ".join(selected))


if __name__ == "__main__":
    main()
