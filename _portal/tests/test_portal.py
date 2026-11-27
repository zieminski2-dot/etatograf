"""Check the publishable static tree, including links shared between features."""
import json
import re
import os
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = Path(os.environ.get("ETATOGRAF_PUBLIC", ROOT / "public"))
HOST = "https://etatograf.pl"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
PILOT = (
    "/zwolnienia/", "/zdarzenia/kruk-2026-zwolnienia-grupowe/", "/firmy/kruk/",
    "/raporty-urzedow/wup-krakow/", "/rynek-pracy/powiat/poznan/", "/zarobki/gmina/lodz/",
    "/nowe-miejsca-pracy/", "/zarobki/porownania/lidl-biedronka/",
    "/zawody/pielegniarka/powiat-piaseczynski/", "/zrodla/",
)

# One pattern for each row of the product workbook, in the workbook order.
FEATURES = """
zwolnienia/
zdarzenia/{zdarzenie}/
firmy/{firma}/
rynek-pracy/powiat/{powiat}/
zarobki/gmina/{gmina}/
zrodla/
metodologia/
nowe-miejsca-pracy/
raporty-urzedow/{urzad}/
zwolnienia/aktualizacje/
zaklady/{zaklad}/
rynek-pracy/wojewodztwo/{region}/
rynek-pracy/gmina/{gmina}/dojazdy/
branze/{branza}/
zarobki/porownania/lidl-biedronka/
firmy/{firma}/zarobki/
zawody/{zawod}/{powiat}/
zawody/{zawod}/
zawody-deficytowe/{powiat}/
budzetowka/ochrona-zdrowia/{zawod}/
alerty/
raporty/tydzien/{tydzien}/
zglos/
dla-mediow/
europa/polska-niemcy/
ai/zawody/
zawody/{zawod}/ai/
przebranzowienie/{zawod}/
budzetowka/{formacja}/
budzetowka/sedziowie/
budzetowka/podwyzki/
zarobki/{rola}/
firmy/{firma}/wlasciciel/
kapital/
porownaj/rynki-pracy/
praca/{powiat}/
""".split()


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.canonical = []
        self.h1 = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        if tag in ("a", "link", "script", "img"):
            target = attrs.get("href", attrs.get("src"))
            if target:
                self.links.append(target)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href"))


def local_file(path):
    result = PUBLIC / unquote(path).lstrip("/")
    return result / "index.html" if result.is_dir() else result


class StaticPortal(unittest.TestCase):
    def test_wage_source_coverage(self):
        data = json.loads((PUBLIC / "eksport/place-gminy.json").read_text())
        municipalities = {row[0]: row for row in data["municipalities"]}
        self.assertEqual(len(data["counties"]), 380)
        self.assertEqual(len(municipalities), 2479)
        self.assertEqual(len(municipalities), len(data["municipalities"]))
        self.assertEqual(set(row[2] for row in municipalities.values()), set(data["voivodeships"]))
        self.assertTrue((PUBLIC / "zarobki/gminy/index.html").is_file())
        self.assertTrue(all(v is None or v > 0 for row in municipalities.values() for v in row[3:7]))

    def test_wage_history(self):
        archive = PUBLIC / "eksport/historia-plac"
        index = json.loads((archive / "index.json").read_text())
        months = index["months"]
        ordinal = [int(m["period"][:4]) * 12 + int(m["period"][5:]) for m in months]
        self.assertEqual(ordinal, list(range(ordinal[0], ordinal[-1] + 1)))
        self.assertEqual(months[0]["period"], "2024-01")
        self.assertGreaterEqual(len(months), 29)
        self.assertTrue(all(set(m["tables"]) == set(index["fields"]) for m in months))
        current = json.loads((PUBLIC / "eksport/place-gminy.json").read_text())
        series = {}
        for region in index["regions"]:
            series.update(json.loads((archive / (region + ".json")).read_text()))
        may = [m["period"] for m in months].index("2026-05")
        for row in current["counties"] + current["municipalities"]:
            history = series[row[0]]
            self.assertEqual(len(history), len(months))
            expected = [int(round(value * 100)) if value is not None else None for value in row[3:7]]
            self.assertEqual(history[may], expected)
        self.assertEqual(series["1061011"][0][1], 608732)
        self.assertTrue(any(record is None for history in series.values() for record in history))
        for path in ("zarobki/gminy", "zarobki/gmina/lodz", "zarobki/gmina/piaseczno",
                     "zarobki/gmina/poznan", "zarobki/gmina/warszawa"):
            html = (PUBLIC / path / "index.html").read_text()
            self.assertIn('datetime="2024-01"', html)
            self.assertIn('datetime="2026-05"', html)
        report = (PUBLIC / "raporty-urzedow/wup-krakow/index.html").read_text()
        self.assertIn("7\u00a0840", report)
        self.assertIn("3\u00a0759", report)

    def test_workbook_coverage(self):
        paths = {urlsplit(n.text).path.lstrip("/") for n in ET.parse(PUBLIC / "sitemap.xml").findall("s:url/s:loc", NS)}
        self.assertEqual(len(FEATURES), 36)
        for template in FEATURES:
            pattern = re.sub(r"{[^}]+}", "[^/]+", template)
            with self.subTest(template=template):
                self.assertTrue(any(re.fullmatch(pattern, path) for path in paths))
        self.assertTrue({"budzetowka/wojsko/", "budzetowka/policja/", "zarobki/programista/"} <= paths)

    def test_all_public_pages(self):
        sitemap = ET.parse(PUBLIC / "sitemap.xml")
        urls = [n.text for n in sitemap.findall("s:url/s:loc", NS)]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue({HOST+p for p in PILOT}.issubset(urls))
        reachable = {}
        for url in urls:
            with self.subTest(url=url):
                path = urlsplit(url).path
                page = Page(local_file(path).read_text())
                self.assertEqual(page.canonical, [url])
                if path != "/":
                    self.assertEqual(page.h1, 1)
                reachable[url] = set()
                for href in page.links:
                    link = urlsplit(urljoin(url, href))
                    if link.netloc and link.netloc != "etatograf.pl":
                        continue
                    if link.scheme not in {"https", "http"}:
                        continue
                    self.assertTrue(local_file(link.path).is_file(), f"Missing {href} at {path}")
                    reachable[url].add(HOST + link.path)
        seen, todo = set(), [HOST + "/"]
        while todo:
            current = todo.pop()
            if current not in seen:
                seen.add(current)
                todo.extend(reachable.get(current, ()))
        self.assertEqual(set(urls) - seen, set(), "Sitemap contains pages unreachable from the homepage")

    def test_feeds(self):
        rss = ET.parse(PUBLIC / "rss.xml")
        items = rss.findall("channel/item")
        self.assertTrue(items)
        self.assertEqual(len(items), len({item.findtext("guid") for item in items}))
        for item in items:
            self.assertTrue(local_file(urlsplit(item.findtext("link")).path).is_file())
        manifest = json.loads((ROOT / "etatograf/portal-files.json").read_text())
        for name in manifest:
            if name.endswith(".xml"):
                ET.parse(PUBLIC / name)


if __name__ == "__main__":
    unittest.main()
