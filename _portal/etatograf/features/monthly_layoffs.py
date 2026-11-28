"""Monthly group layoff articles and the Ministry's historical county series."""

import csv
import json
from datetime import date, datetime, timezone
from email.utils import format_datetime
from html import escape
from xml.etree import ElementTree as ET

ARCHIVE = "/zwolnienia/miesieczne/"
EXPORT = "/eksport/zwolnienia-mrpips/"
RSS = "/rss/zwolnienia-miesieczne.xml"
RSS_TITLE = "Etatograf – miesięczne raporty o zwolnieniach grupowych"
DEFINITION_BREAK = "2010-01"
DEFINITION_NOTE = ("W 2009 r. formularz MRPiPS obejmował zwolnienia z przyczyn dotyczących zakładu pracy. "
                   "Od stycznia 2010 r. formularz podaje zwolnienia grupowe. "
                   "Porównania zmian obejmują miesiące z tą samą definicją.")
COUNTY_SUM_NOTE = ("Wartości dla Polski i województw są sumami sprawozdań powiatowych. "
                   "Liczby zakładów to sumy wykazanych w powiatach zakładów. "
                   "Ten sam pracodawca może być wykazany w kilku powiatach.")
MONTHS = ("styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec",
          "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień")
LABELS = {
    "planned_firms": "Zakłady zgłaszające zamiar zwolnień",
    "planned_people": "Osoby objęte zgłoszeniami zamiaru zwolnień",
    "actual_firms": "Zakłady, które dokonały zwolnień",
    "actual_people": "Osoby zwolnione",
    "pending_firms": "Zakłady z aktywnymi zgłoszeniami",
    "pending_people": "Osoby objęte aktywnymi zgłoszeniami",
    "unemployed": "Zarejestrowani bezrobotni",
    "vacancies": "Zgłoszone wolne miejsca pracy i miejsca aktywizacji zawodowej",
}


def month_label(period):
    year, month = period.split("-")
    return f"{MONTHS[int(month) - 1]} {year}"


def number(value):
    return "—" if value is None else f"{value:,}".replace(",", "\u00a0")


def people_accusative(value):
    if value == 1:
        noun = "osobę"
    elif value % 10 in (2, 3, 4) and value % 100 not in (12, 13, 14):
        noun = "osoby"
    else:
        noun = "osób"
    return f"{number(value)} {noun}"


def percentage(value):
    return f"{value:.1f}".replace(".", ",") + "%"


def movement(current, previous):
    if current is None or previous is None:
        return "—"
    difference = current - previous
    sign = "+" if difference > 0 else "−" if difference < 0 else ""
    count = sign + number(abs(difference))
    if previous == 0:
        return count
    return f"{count} ({sign}{percentage(abs(difference) * 100 / previous)})"


def link(path, label):
    return f'<a href="{escape(path, quote=True)}">{escape(label)}</a>'


def time_tag(value):
    return f'<time datetime="{value}">{value}</time>'


def table(caption, headings, rows):
    header = "".join(f'<th scope="col">{escape(item)}</th>' for item in headings)
    body = "".join(
        f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"
        for label, *cells in rows
    )
    return (f'<div class="table-scroll monthly-data" tabindex="0" aria-label="{escape(caption, quote=True)}">'
            f'<table><caption>{escape(caption)}</caption><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>')


def offset(period, months):
    year, month = map(int, period.split("-"))
    target_year, target_month = divmod(year * 12 + month - 1 + months, 12)
    return f"{target_year:04d}-{target_month + 1:02d}"


def topic(period):
    if period < DEFINITION_BREAK:
        return "Zwolnienia z przyczyn dotyczących zakładu pracy"
    return "Zwolnienia grupowe"


def rss_date(value):
    return format_datetime(datetime.fromisoformat(value).replace(tzinfo=timezone.utc), usegmt=True)


class LayoffArchive:
    def __init__(self, public):
        directory = public / EXPORT.strip("/")
        self.legacy_csv = directory / "przed-2009.csv"
        index = directory / "index.json"
        self.periods = {}
        self.rows = {}
        self.earlier_series = None
        earlier_metadata = directory / "przed-2009.json"
        if (directory / "przed-2009.csv").is_file():
            self.earlier_series = (json.loads(earlier_metadata.read_text(encoding="utf-8"))
                                   if earlier_metadata.is_file() else {})
        if not index.exists():
            return

        document = json.loads(index.read_text(encoding="utf-8"))
        if document["version"] != 1:
            raise ValueError("Unsupported MRPiPS history version")
        self.periods = document["periods"]
        self.fields = document["fields"]
        for year in {period[:4] for period in self.periods}:
            annual = json.loads((directory / f"{year}.json").read_text(encoding="utf-8"))
            for period, rows in annual.items():
                if period in self.periods:
                    self.rows[period] = {
                        code: dict(zip(["name"] + self.fields, row)) for code, row in rows.items()
                    }
        for period, metadata in self.periods.items():
            if "0000" not in self.rows.get(period, {}):
                raise ValueError(f"Missing Poland totals for {period}")
            date.fromisoformat(period + "-01")
            date.fromisoformat(metadata["published"])
            date.fromisoformat(metadata["modified"])
        self.has_csv = (directory / "historia.csv").is_file()

    def national(self, period):
        return self.rows.get(period, {}).get("0000", {})

    @property
    def article_periods(self):
        return sorted((period for period, info in self.periods.items() if info.get("article")), reverse=True)

    @staticmethod
    def article_path(period):
        return f"{ARCHIVE}{period}/"

    def summary(self, period):
        current = self.national(period)
        label = month_label(period).capitalize()
        if current.get("actual_people") is None or current.get("planned_people") is None:
            return f"{label}. {topic(period)} według danych urzędów pracy."
        actual = people_accusative(current["actual_people"])
        planned = people_accusative(current["planned_people"])
        detail = " z przyczyn dotyczących zakładu pracy" if period < DEFINITION_BREAK else ""
        return (f"{label}. Zgłoszenia zamiaru zwolnień objęły {planned}. "
                f"Według urzędów pracy w tym miesiącu zwolniono {actual}{detail}.")

    def teaser(self):
        if not self.periods:
            return ""
        if self.article_periods:
            period = self.article_periods[0]
            label = f"{topic(period)} · {month_label(period)}"
            featured = f"<h2>{link(self.article_path(period), label)}</h2><p>{self.summary(period)}</p>"
        else:
            featured = "<h2>Zwolnienia grupowe według MRPiPS</h2>"
        return (f'<section class="monthly-teaser" aria-label="Miesięczne dane o zwolnieniach">{featured}'
                f'<p>{link(ARCHIVE, "Archiwum zwolnień według powiatów")}</p></section>')

    def county_table(self, period, field, title):
        counties = [(code, row) for code, row in self.rows[period].items()
                    if len(code) == 4 and code.isdigit() and not code.endswith("00")]
        ranked = sorted(((code, row) for code, row in counties if (row.get(field) or 0) > 0),
                        key=lambda entry: (-entry[1][field], entry[1]["name"], entry[0]))
        if not ranked:
            return f"<h3>{title}</h3><p>W opublikowanych danych powiatowych brak wartości dodatnich.</p>"
        national = self.national(period).get(field)
        return table(title, ("Powiat", "Osoby", "Udział w liczbie dla Polski"), (
            (link(f"{ARCHIVE}?powiat={code}", row["name"]), number(row[field]),
             percentage(row[field] * 100 / national) if national and row[field] <= national else "—")
            for code, row in ranked[:10]
        ))

    def article(self, period):
        info = self.periods[period]
        current = self.national(period)

        def comparable(periods_back):
            previous = offset(period, -periods_back)
            if previous < DEFINITION_BREAK <= period:
                return {}
            return self.national(previous)

        prior_month = comparable(1)
        prior_year = comparable(12)
        modified = max(
            [info["modified"]]
            + [self.periods[offset(period, -distance)]["modified"]
               for distance, comparison in ((1, prior_month), (12, prior_year)) if comparison]
        )
        headings = ("Wskaźnik", "Wartość", "Zmiana m/m", "Zmiana r/r")

        def metrics(fields):
            return ((LABELS[field], number(current.get(field)), movement(current.get(field), prior_month.get(field)),
                     movement(current.get(field), prior_year.get(field))) for field in fields)

        flows = table("Zgłoszenia i zwolnienia w ciągu miesiąca", headings,
                      metrics(("planned_firms", "planned_people", "actual_firms", "actual_people")))
        stocks = table("Stan na koniec miesiąca", headings,
                       metrics(("pending_firms", "pending_people", "unemployed")))
        context = table("Zgłoszenia wolnych miejsc w ciągu miesiąca", headings, metrics(("vacancies",)))
        dates = f"Publikacja {time_tag(info['published'])}."
        if modified != info["published"]:
            dates += f" Aktualizacja {time_tag(modified)}."
        articles = self.article_periods
        index = articles.index(period)
        neighbors = []
        if index + 1 < len(articles):
            older = articles[index + 1]
            neighbors.append(link(self.article_path(older), f"Starszy raport · {month_label(older)}"))
        if index:
            newer = articles[index - 1]
            neighbors.append(link(self.article_path(newer), f"Nowszy raport · {month_label(newer)}"))
        links = " · ".join([link(ARCHIVE + "#historia", "Historia według powiatów"), *neighbors])
        method = f'<p class="note">{DEFINITION_NOTE}</p>' if period < "2011-01" else ""
        is_county_sum = info.get("aggregation") == "county_sum"
        if is_county_sum:
            method += f'<p class="note">{COUNTY_SUM_NOTE}</p>'
        basis = "suma sprawozdań powiatowych" if is_county_sum else "opublikowana liczba dla Polski"
        body = f"""
        <p class="note">{dates}</p>{method}
        <h2>Polska</h2>{flows}{stocks}{context}
        <p>Zgłoszenia zamiaru zwolnień i dokonane zwolnienia dotyczą zdarzeń z danego miesiąca.
        Aktywne zgłoszenia i bezrobocie rejestrowane to stan na koniec miesiąca. Zgłoszenie
        zamiaru może dotyczyć zwolnień w późniejszych miesiącach. Zmiany m/m oraz r/r odnoszą
        wartości do poprzedniego miesiąca i tego samego miesiąca rok wcześniej. Przy podstawie zero
        pokazujemy wyłącznie różnicę liczbową. Kreska oznacza brak wartości lub porównania.
        Zgłoszone wolne miejsca pracy obejmują również miejsca aktywizacji zawodowej rejestrowane przez urzędy pracy.</p>
        <h2>Powiaty z największą liczbą osób</h2>
        {self.county_table(period, 'actual_people', 'Dokonane zwolnienia')}
        {self.county_table(period, 'planned_people', 'Zgłoszenia zamiaru zwolnień')}
        <p>Podstawą udziału jest {basis} dla tego samego miesiąca i wskaźnika.
        Dane przypisano do powiatów według sprawozdań urzędów pracy.</p>
        <p>{links}</p>
        """
        heading = topic(period) + (" w Polsce" if period >= DEFINITION_BREAK else "")
        title = f"{heading} · {month_label(period)}"
        return dict(path=self.article_path(period), title=title, description=self.summary(period), section="firmy",
                    published=info["published"], lastmod=modified, body=body,
                    sources=[("MRPiPS · sprawozdanie o rynku pracy i tablice powiatowe", info["source"])])

    def pages(self):
        if not self.periods:
            return []
        periods = sorted(self.periods, reverse=True)
        article_rows = [self.article(period) for period in self.article_periods]
        index_rows = []
        for period in periods:
            info = self.periods[period]
            month = month_label(period)
            if period < DEFINITION_BREAK:
                month += " · definicja z 2009 r."
            if info.get("aggregation") == "county_sum":
                month += " · suma powiatów"
            label = link(self.article_path(period), month) if info.get("article") else escape(month)
            values = self.national(period)
            index_rows.append((label, number(values.get("actual_people")), number(values.get("planned_people")),
                               number(values.get("pending_people")), link(info["source"], "MRPiPS")))
        csv = (f'<a href="{EXPORT}historia.csv" download>Pobierz pełną historię (CSV)</a> · '
               if self.has_csv else "")
        years = sorted({period[:4] for period in periods}, reverse=True)
        downloads = " · ".join(f'<a href="{EXPORT}{year}.json" download>{year}</a>' for year in years)
        method = f'<p class="note">{DEFINITION_NOTE}</p>' if periods[-1] < DEFINITION_BREAK else ""
        if any(info.get("aggregation") == "county_sum" for info in self.periods.values()):
            method += f'<p class="note">Miesiące oznaczone „suma powiatów” pochodzą z tablic powiatowych. {COUNTY_SUM_NOTE}</p>'
        earlier = ""
        if self.earlier_series is not None:
            first = self.earlier_series.get("first_period")
            last = self.earlier_series.get("last_period")
            geography = self.earlier_series.get("geography")
            span = f" · {month_label(first)} – {month_label(last)}" if first and last else ""
            area = f" · {escape(geography)}" if geography else ""
            earlier = (f'<p><a href="{EXPORT}przed-2009.csv" download>Pobierz dane sprzed 2009 r. (CSV)</a>. '
                       f"Osobna seria miesięczna{span}{area}.</p>")
            earlier += self.national_before_2009()
        body = f"""
        <section id="historia" aria-labelledby="powiaty-title"><h2 id="powiaty-title">Historia według województw i powiatów</h2>
        <p>Wybierz Polskę, województwo lub powiat, aby porównać zgłoszenia ze zwolnieniami.</p>{method}
        <div class="monthly-controls" data-monthly-controls hidden>
        <label>Szukaj obszaru <input type="search" id="monthly-county-query" autocomplete="off" placeholder="Nazwa lub kod TERYT"></label>
        <label>Obszar <select id="monthly-county"></select></label>
        <label>Rok <select id="monthly-year"><option value="">Wszystkie lata</option>
        {''.join(f'<option value="{year}">{year}</option>' for year in years)}</select></label>
        <button type="button" id="monthly-download">Pobierz wybrane dane (CSV)</button></div>
        <p role="status" id="monthly-status"></p><div id="monthly-results"></div>
        <noscript><p>Włącz JavaScript, aby wybrać obszar. Dane wszystkich powiatów można pobrać poniżej.</p></noscript>
        <p>{csv}<a href="{EXPORT}index.json" download>Indeks danych (JSON)</a></p>{earlier}
        <details><summary>Dane wszystkich powiatów według roku (JSON)</summary><p>{downloads}</p></details>
        </section>
        <h2>Wszystkie dostępne miesiące</h2>
        {table("Polska · liczba osób", ("Miesiąc", "Zwolnione", "W zgłoszeniach zamiaru",
              "W aktywnych zgłoszeniach na koniec miesiąca", "Źródło"), index_rows)}
        <p>Archiwum obejmuje {len(periods)} dostępnych miesięcy ({month_label(periods[-1])} – {month_label(periods[0])}).
        Kreska oznacza brak opublikowanej wartości. Zero oznacza, że urząd sprawozdał wartość zerową.</p>
        <p>{link(RSS, 'Subskrybuj miesięczne raporty (RSS)')}</p>
        <script defer src="/monthly-layoffs.js"></script>
        """
        archive = dict(path=ARCHIVE, title="Zwolnienia grupowe · archiwum miesięczne i powiatowe",
                       description="Dane MRPiPS o zgłoszonych i dokonanych zwolnieniach grupowych w Polsce. Porównaj miesiące i sprawdź historię powiatu.",
                       section="firmy", body=body, lastmod=max(info["modified"] for info in self.periods.values()))
        return [archive, *article_rows]


    def national_before_2009(self):
        if self.earlier_series is None:
            return ""
        with self.legacy_csv.open(encoding="utf-8-sig", newline="") as handle:
            records = [row for row in csv.DictReader(handle) if row["sektor"] == "ogółem"]
        years = sorted({row["okres"][:4] for row in records}, reverse=True)
        output = ['<section id="przed-2009"><h2>Polska przed 2009 rokiem</h2>',
                  '<p>Ówczesne sprawozdania obejmują zwolnienia z przyczyn dotyczących zakładu pracy. '
                  'Wybierz rok, aby zobaczyć liczby krajowe za poszczególne miesiące. '
                  'W pliku CSV dostępny jest również podział na sektor publiczny i prywatny.</p>']
        for year in years:
            selected = sorted((r for r in records if r["okres"].startswith(year)), key=lambda r: r["okres"], reverse=True)
            rows = [(escape(month_label(r["okres"])), number(int(r["osoby objęte zgłoszeniami w miesiącu"])),
                     number(int(r["osoby zwolnione w miesiącu"])), link(r["źródło"], "Tabela ministerstwa"))
                    for r in selected]
            output.append(f'<details><summary>{year} · {len(rows)} mies.</summary>' +
                          table("Polska · " + year, ("Miesiąc", "Osoby objęte zgłoszeniami", "Osoby zwolnione", "Źródło"), rows)
                          + '</details>')
        output.append('</section>')
        return ''.join(output)

    def rss(self, pages, origin):
        root = ET.Element("rss", version="2.0", attrib={"xmlns:atom": "http://www.w3.org/2005/Atom"})
        channel = ET.SubElement(root, "channel")
        ET.SubElement(channel, "title").text = RSS_TITLE
        ET.SubElement(channel, "link").text = origin + ARCHIVE
        ET.SubElement(channel, "description").text = ("Miesięczne raporty Etatografu na podstawie danych MRPiPS. "
                                                      + (DEFINITION_NOTE if any(period < DEFINITION_BREAK for period in self.periods)
                                                         else "Dane o zwolnieniach grupowych."))
        ET.SubElement(channel, "language").text = "pl-PL"
        ET.SubElement(channel, "atom:link", href=origin + RSS, rel="self", type="application/rss+xml")
        articles = sorted((page for page in pages if "published" in page),
                          key=lambda page: page["path"], reverse=True)
        if articles:
            ET.SubElement(channel, "lastBuildDate").text = rss_date(max(page["lastmod"] for page in articles))
        for page in articles:
            item = ET.SubElement(channel, "item")
            path = origin + page["path"]
            ET.SubElement(item, "title").text = page["title"]
            ET.SubElement(item, "link").text = path
            ET.SubElement(item, "guid", isPermaLink="true").text = path
            ET.SubElement(item, "pubDate").text = rss_date(page["published"])
            ET.SubElement(item, "description").text = page["description"]
        return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"
