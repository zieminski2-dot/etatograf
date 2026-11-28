"""Validate public reports, archive completeness, and search discovery paths."""
import csv
import json
import os
from datetime import date
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(os.environ.get("ETATOGRAF_PUBLIC", Path(__file__).resolve().parents[1] / "public"))
ARCHIVE = ROOT / "eksport/zwolnienia-mrpips"
URL = "https://etatograf.pl/zwolnienia/miesieczne/"


class Reports(unittest.TestCase):
    def test_national_archive_before_2009(self):
        meta = json.loads((ARCHIVE / "przed-2009.json").read_bytes())
        self.assertEqual((meta["first_period"], meta["last_period"], meta["months"]), ("2001-01", "2008-12", 96))
        with (ARCHIVE / "przed-2009.csv").open(encoding="utf-8-sig", newline="") as rows:
            national = {r["okres"]: r for r in csv.DictReader(rows) if r["sektor"] == "ogółem"}
        self.assertEqual(len(national), 96)
        self.assertEqual(national["2001-06"]["osoby objęte zgłoszeniami w miesiącu"], "15411")
        self.assertEqual(national["2008-12"]["osoby zwolnione w miesiącu"], "5252")
        html = (ROOT / "zwolnienia/miesieczne/index.html").read_text()
        self.assertIn('id="przed-2009"', html)
        self.assertIn("styczeń 2001", html)

    def test_publication(self):
        index = json.loads((ARCHIVE / "index.json").read_bytes())
        periods = index["periods"]
        articles = sorted(p for p, m in periods.items() if m["article"])
        latest = articles[-1]
        self.assertIn("2026-10", periods)
        for path in ("index.html", "zwolnienia/index.html", "zwolnienia/miesieczne/index.html"):
            self.assertIn("/zwolnienia/miesieczne/" + latest + "/", (ROOT / path).read_text())
        feed = ET.parse(ROOT / "rss/zwolnienia-miesieczne.xml")
        self.assertEqual(feed.findtext("channel/item/link"), URL + latest + "/")
        self.assertIn(URL + latest + "/", (ROOT / "rss.xml").read_text())
        sitemap = {u.findtext("{*}loc"):u.findtext("{*}lastmod") for u in ET.parse(ROOT / "sitemap.xml").getroot()}
        records = 0
        for year in sorted({p[:4] for p in periods}):
            shard = json.loads((ARCHIVE / (year + ".json")).read_bytes())
            for p, areas in shard.items():
                meta = periods[p]
                self.assertEqual(len(areas["0000"]), len(index["fields"]) + 1)
                self.assertGreaterEqual(len(areas), 390)
                records += len(areas)
                self.assertLessEqual(date.fromisoformat(meta["published"]), date.fromisoformat(meta["modified"]))
                if meta["article"]:
                    self.assertGreaterEqual(sitemap[URL + p + "/"], meta["modified"])
                    self.assertIn("application/ld+json", (ROOT / "zwolnienia/miesieczne" / p / "index.html").read_text())
        with (ARCHIVE / "historia.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = csv.reader(f, delimiter=";")
            self.assertEqual(next(rows)[-3:], ["zakres sprawozdania", "sposób wyliczenia", "źródło"])
            csv_records = 0
            for row in rows:
                period, area = row[:2]
                scope, method, source = row[-3:]
                self.assertEqual(source, periods[period]["source"])
                self.assertEqual(scope, "zwolnienia z przyczyn dotyczących zakładu pracy" if period < "2010-01" else "zwolnienia grupowe")
                summed = area in periods[period].get("summed_areas", [])
                self.assertEqual(method, "suma danych powiatowych" if summed else "dane ze sprawozdania")
                csv_records += 1
            self.assertEqual(csv_records, records)


if __name__ == "__main__":
    unittest.main()
