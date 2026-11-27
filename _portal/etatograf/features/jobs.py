"""Dated local forecasts, occupations, recruitment and GenAI exposure."""

import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlencode


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "portal-jobs.json"
PIASECZNO = "powiat-piaseczynski"
WARSAW = "warszawa"
BAROMETER = "https://barometrzawodow.pl"
NURSING_MAP = (
    "Barometr Zawodów 2026 – mapa dla pielęgniarek i położnych w Mazowieckiem",
    BAROMETER + "/modul/prognozy-na-mapach-wyniki?"
    "map_details=counties&map_type=province&profession%5B0%5D=8862&province%5B0%5D=7&relation=1&year%5B0%5D=2026",
)
NASK = ("NASK – indeks i raport dla polskiego rynku pracy", "https://www.nask.pl/indeks")
ILO = ("Gmyrek i in. (2025), ILO Working Paper 140 – tabela A1", "https://www.ilo.org/sites/default/files/2025-05/WP140_web.pdf#page=51")
ILO_EXPLORER = ("Pełny indeks ILO–NASK i oceny poszczególnych zadań", "https://pgmyrek.github.io/ai-exposure-explorer/")
CC = ("Licencja CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
KZIS = ("Klasyfikacja zawodów i specjalności – rozporządzenie z 2025 r.", "https://eli.gov.pl/eli/DU/2025/1534/ogl")
ESCO = ("Komisja Europejska – klasyfikacja kompetencji i zawodów ESCO", "https://esco.ec.europa.eu/pl/classification")
MZ_NURSE = ("Ministerstwo Zdrowia – kwalifikacje pielęgniarki i położnej", "https://www.gov.pl/web/zdrowie/o-zawodach-pielegniarki-i-poloznej")
NURSE_LAW = ("Ustawa o zawodach pielęgniarki i położnej", "https://eli.gov.pl/eli/DU/2024/814/ogl")
NURSE_OFFERS = ("Warszawska Okręgowa Izba Pielęgniarek i Położnych – ogłoszenia branżowe", "https://woipip.pl/oferty/")
MEDICAL_REGISTER = ("Ministerstwo Zdrowia – rejestr osób uprawnionych do wykonywania zawodu medycznego", "https://www.gov.pl/web/zdrowie/centralny-rejestr-osob-uprawnionych-do-wykonywania-zawodu-medycznego")
MEDICAL_CARE = ("Zintegrowana Platforma Edukacyjna – kwalifikacja MED.14 opiekuna medycznego", "https://zpe.gov.pl/a/podstawy-prawno-etyczne-zawodu-opiekun-medyczny/DorMFNKvN")
LOGISTICS = ("Zintegrowana Platforma Edukacyjna – zadania i kwalifikacje technika logistyka", "https://zpe.gov.pl/a/zadania-zawodowe/DUZVogKB0")
UDT = ("UDT – bezpieczna eksploatacja i kwalifikacje do obsługi wózków podnośnikowych", "https://www.udt.gov.pl/images/kampania/przewodniki-i-wytyczne-udt/files/pdf/PRZEWODNIK_BTW_UDT_WCAG_4.pdf")
WELDING = ("Przepisy BHP przy pracach spawalniczych – § 27", "https://eli.gov.pl/eli/DU/2000/470/ogl")
CODING = ("Zintegrowana Platforma Edukacyjna – kwalifikacje technika programisty", "https://zpe.gov.pl/a/egzamin-zawodowy/DOg0XjgOj")
ACCOUNTING = ("Ustawa o finansach publicznych – wymagania dla głównego księgowego, art. 54", "https://eli.gov.pl/api/acts/DU/2024/1530/text.html")
PAYROLL = ("Zintegrowany Rejestr Kwalifikacji – zarządzanie obsługą spraw kadrowych", "https://kwalifikacje.gov.pl/wyszukiwarka-kwalifikacji/kwalifikacje/kwalifikacja,12649/")
EPRACA = ("Ministerstwo Rodziny, Pracy i Polityki Społecznej – baza ePraca", "https://www.gov.pl/web/rodzina/ePraca")
SCRIPT = '<script src="/job-tools.js" defer></script>'

LEVELS = {
    "none": "Poza progami ekspozycji",
    "minimal": "Minimalna ekspozycja",
    "g1": "Gradient 1 · niska",
    "g2": "Gradient 2 · umiarkowana",
    "g3": "Gradient 3 · znaczna",
    "g4": "Gradient 4 · najwyższa",
}
FORECAST_LABELS = {
    "large_deficit": "Duży deficyt",
    "deficit": "Deficyt",
    "balance": "Równowaga popytu i podaży",
}
EXPOSURE_NOTE = (
    "Indeks opisuje techniczny potencjał generatywnej AI względem zadań w grupie zawodowej. "
    "Średnia na skali od 0 do 1 i różnice między zadaniami wyznaczają kategorię ekspozycji. "
    "Sama wartość nie określa prawdopodobieństwa utraty pracy ani odsetka stanowisk do likwidacji."
)
ATTRIBUTION = (
    "Źródło danych: Gmyrek, Berg, Kamiński, Konopczyński, Ładna, Nafradi, Rosłaniec i Troszyński (2025), "
    "„Generative AI and Jobs: A Refined Global Index of Occupational Exposure”, ILO Working Paper 140, © ILO, CC BY 4.0. "
    "Nazwy grup i kategorii podano po polsku na potrzeby Etatografu. "
    "Adaptacja nie była przygotowana, sprawdzona ani zatwierdzona przez ILO. "
    "Odpowiedzialność za jej treść i dokładność ponosi autor adaptacji."
)

# Jobs in one Barometer group can map to several distinct ISCO-08 groups.
PROFILES = {
    "pielegniarka": {
        "name": "Pielęgniarka / pielęgniarz",
        "group": "Pielęgniarki i położne",
        "isco": 2221,
        "summary": "Pielęgniarki i pielęgniarze planują i prowadzą opiekę nad pacjentami, obserwują ich stan oraz uczestniczą w leczeniu i edukacji zdrowotnej.",
        "entry": "Typowa ścieżka w Polsce obejmuje studia na kierunku pielęgniarstwo i uzyskanie prawa wykonywania zawodu. Ustawa określa też zasady uznawania innych kwalifikacji.",
        "ai_examples": (
            ("Wsparcie dokumentacji i edukacji", "Przygotowanie szkicu ogólnych materiałów edukacyjnych i porządkowanie roboczych szablonów."),
            ("Opieka przy pacjencie", "Ocena stanu pacjenta, wykonywanie procedur i reagowanie na zmiany wymagają czynności na miejscu oraz kwalifikacji."),
        ),
        "transitions": (
            ("Rejestracja medyczna", "Komunikacja z pacjentami, znajomość obiegu informacji i terminologii.", "Poznaj system rejestracji, zasady ochrony danych i wymagania konkretnego ogłoszenia."),
            ("Opiekun medyczny", "Kontakt z pacjentem, pomoc w pielęgnacji i współpraca z zespołem.", "Sprawdź kwalifikacje przewidziane dla opiekuna medycznego, w tym ścieżkę MED.14, i zasady wpisu do rejestru osób uprawnionych."),
        ),
        "sources": (MZ_NURSE, NURSE_LAW, NURSING_MAP, NURSE_OFFERS),
        "transition_sources": (MEDICAL_CARE, MEDICAL_REGISTER),
    },
    "magazynier": {
        "name": "Magazynier / magazynierka",
        "group": "Magazynierzy",
        "isco": 4321,
        "summary": "Magazynier przyjmuje, przechowuje i wydaje towary oraz rejestruje ich przepływ w systemie magazynowym.",
        "entry": "W pracy przydają się obsługa systemu magazynowego, inwentaryzacja i znajomość zasad BHP. Obsługa wózka jezdniowego podnośnikowego z mechanicznym napędem podnoszenia wymaga odpowiednich kwalifikacji.",
        "ai_examples": (
            ("Ewidencja", "Tworzenie szkicu instrukcji, grupowanie opisów błędów i podsumowywanie powodów rozbieżności w dokumentacji."),
            ("Przyjęcie i wydanie towaru", "Sprawdzenie ilości i stanu dostawy, liczenie zapasów i obsługa sprzętu nadal zależą od pracy na miejscu."),
        ),
        "transitions": (
            ("Technik logistyk", "Kontrola stanów, dokumentacja, obieg dostaw i obsługa oprogramowania magazynowego.", "Dołóż planowanie transportu. Ścieżka kształcenia obejmuje SPL.01 (obsługa magazynów) i SPL.04 (organizacja transportu)."),
            ("Praca w magazynie z obsługą wózka", "Lokalizacja towarów, przepływ palet i znajomość stref magazynu.", "Zweryfikuj rodzaj urządzenia i wymagane zaświadczenie kwalifikacyjne do jego obsługi."),
        ),
        "sources": (LOGISTICS, UDT),
        "transition_sources": (),
    },
    "ksiegowy": {
        "name": "Samodzielna księgowa / samodzielny księgowy",
        "group": "Samodzielni księgowi",
        "isco": 2411,
        "summary": "Samodzielna księgowość obejmuje prowadzenie rozliczeń, analizę dokumentów i przygotowanie sprawozdań w zakresie ustalonym przez pracodawcę.",
        "entry": "Sprawdź, jakiego zakresu samodzielności i znajomości przepisów oczekuje pracodawca. Dla głównego księgowego jednostki sektora finansów publicznych ustawowe wymagania wskazuje art. 54 ustawy o finansach publicznych.",
        "ai_examples": (
            ("Obieg dokumentów", "Przygotowanie szkicu instrukcji lub opisanie potencjalnych rozbieżności w danych do dalszego sprawdzenia."),
            ("Weryfikacja rozliczeń", "Klasyfikacja nietypowej transakcji i zatwierdzanie rozliczenia wymagają sprawdzenia podstawy prawnej oraz dokumentów źródłowych."),
        ),
        "transitions": (
            ("Kadry i płace", "Praca z dokumentami, kontrola terminów i uzgadnianie rozliczeń.", "Uzupełnij prawo pracy i naliczanie wynagrodzeń. W ZRK można sprawdzić zakres kwalifikacji związanej z obsługą spraw kadrowych."),
            ("Analiza finansowa", "Znajomość sprawozdań, rozliczeń i zależności między pozycjami rachunku wyników.", "Przećwicz budżetowanie, analizę odchyleń i czytelne objaśnianie danych odbiorcom spoza księgowości."),
        ),
        "sources": (ACCOUNTING,),
        "transition_sources": (PAYROLL,),
    },
    "programista": {
        "name": "Programista / programistka aplikacji",
        "group": "Programiści",
        "isco": 2514,
        "summary": "Programowanie aplikacji łączy tworzenie i utrzymanie kodu, testowanie zmian oraz pracę z wymaganiami użytkowników.",
        "entry": "Jedna ze ścieżek formalnego kształcenia to technik programista z kwalifikacjami INF.03 i INF.04. Ogłoszenia o pracę precyzują stos technologiczny i wymagane doświadczenie.",
        "ai_examples": (
            ("Wsparcie kodowania", "Szkice funkcji, przykładowe dane testowe i wstępne wyjaśnienia fragmentów kodu."),
            ("Weryfikacja i wdrożenie", "Sprawdzenie zgodności z wymaganiami, testy na rzeczywistych integracjach i ocena konsekwencji zmiany dla użytkownika."),
        ),
        "transitions": (
            ("Testowanie oprogramowania", "Debugowanie, rozumienie kodu i odtwarzanie błędów.", "Przećwicz projektowanie przypadków testowych, raportowanie błędów i automatyzację testów odpowiednią do danej roli."),
            ("Analiza systemowa", "Znajomość ograniczeń technicznych, interfejsów i przepływu danych.", "Dołóż zbieranie wymagań, modelowanie procesów i uzgadnianie kryteriów odbioru ze stroną biznesową."),
        ),
        "sources": (CODING,),
        "transition_sources": (),
    },
    "spawacz": {
        "name": "Spawacz / spawaczka",
        "group": "Spawacze",
        "isco": 7212,
        "summary": "Spawacze przygotowują elementy, łączą je zgodnie z dokumentacją techniczną i oceniają wykonane połączenia w zakresie swoich zadań.",
        "entry": "Sprawdź metodę spawania i zakres wymaganych dokumentów w ogłoszeniu. Zasady dotyczące kwalifikacji przy pracach spawalniczych określa § 27 rozporządzenia BHP.",
        "ai_examples": (
            ("Wsparcie dokumentacji", "Przygotowanie roboczego raportu lub uporządkowanie terminologii w dokumentacji warsztatowej."),
            ("Łączenie elementów", "Przygotowanie stanowiska, ustawienie elementów i wykonanie spoiny wymagają sprzętu oraz praktycznych kwalifikacji."),
        ),
        "transitions": (
            ("Montaż konstrukcji metalowych", "Czytanie dokumentacji technicznej, pomiary i przygotowanie elementów.", "Przećwicz dopasowanie i skręcanie elementów. Wymogi dotyczące pracy na wysokości i uprawnień zależą od stanowiska."),
            ("Ślusarstwo", "Pomiary, wykonywanie prac warsztatowych i obróbka elementów metalowych.", "Uzupełnij umiejętności trasowania, wiercenia i montażu. Sprawdź materiały oraz wyposażenie wskazane w ogłoszeniu."),
        ),
        "sources": (WELDING,),
        "transition_sources": (),
    },
}

VACANCY_SOURCES = {
    PIASECZNO: (
        ("Powiatowy Urząd Pracy w Piasecznie – oferty w powiecie", "https://piaseczno.praca.gov.pl/oferty-pracy"),
        ("BIP Powiatu Piaseczyńskiego – nabory w jednostkach powiatowych", "https://bip.piaseczno.pl/artykuly/aktualne-1"),
        ("BIP Miasta i Gminy Piaseczno – nabory", "https://bip.piaseczno.eu/oferty-pracy/22"),
    ),
    WARSAW: (
        ("Urząd Pracy m.st. Warszawy – oferty w Warszawie", "https://warszawa.praca.gov.pl/oferty-pracy"),
        ("Elektroniczna Tablica Ogłoszeń m.st. Warszawy – ogłoszenia o naborze", "https://eto.um.warszawa.pl/category/94/announcement"),
    ),
}
VACANCIES = {
    PIASECZNO: (
        (
            "Referent lub specjalista ds. administracyjno-organizacyjnych",
            "Centrum Usług Wspólnych w Piasecznie",
            "2026-11-18", "2026-11-30T15:30:00+01:00", "30.11.2026, godz. 15:30",
            "https://bip.piaseczno.eu/oferta-pracy/15707/referent-lub-specjalista-w-referacie-administrayjno-organizacyjnym-w-centrum-uslug-wspolnych-w-piasecznie",
        ),
        (
            "Inspektor ds. zieleni",
            "Urząd Miasta i Gminy Piaseczno",
            "2026-11-19", "2026-12-04T00:00:00+01:00", "03.12.2026",
            "https://bip.piaseczno.eu/oferta-pracy/15712/inspektor-ds-zieleni-kobieta-mezczyzna-w-wydziale-ochrony-srodowiska-i-gospodarki-rolnej",
        ),
    ),
    WARSAW: (
        (
            "Inspektor ds. architektury i urbanistyki",
            "Urząd m.st. Warszawy, dzielnica Mokotów",
            "2026-11-19", "2026-12-01T00:00:00+01:00", "30.11.2026",
            "https://eto.um.warszawa.pl/category/94/announcement/165851",
        ),
        (
            "Podinspektor ds. polityki społecznej",
            "Urząd m.st. Warszawy, dzielnica Praga-Południe",
            "2026-11-20", "2026-12-03T00:00:00+01:00", "02.12.2026",
            "https://eto.um.warszawa.pl/category/94/announcement/165867",
        ),
    ),
}


def page(path, title, description, body, sources=()):
    return dict(path=path, title=title, description=description, section="zawody", body=body, sources=list(sources))


def paragraph(value, css_class=""):
    attrs = f' class="{css_class}"' if css_class else ""
    return f"<p{attrs}>{escape(value)}</p>"


def link(label, url):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def links(items):
    return '<ul class="link-list">' + "".join(f"<li>{link(label, url)}</li>" for label, url in items) + "</ul>"


def table(headers, rows, caption):
    # Cells are escaped where they are assembled so some can include links and time elements.
    headings = "".join(f'<th scope="col">{escape(label)}</th>' for label in headers)
    body = []
    for cells, attrs in rows:
        first, *rest = cells
        contents = f'<th scope="row">{first}</th>' + "".join(f"<td>{cell}</td>" for cell in rest)
        body.append(f"<tr{attrs}>{contents}</tr>")
    return (
        '<div class="table-scroll" role="region" tabindex="0" aria-label="' + escape(caption) + '">'
        '<table class="data-table"><caption>' + escape(caption) + "</caption><thead><tr>"
        + headings + "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>"
    )


def barometer_source(county, year):
    params = urlencode({
        "county": county["county"], "form-group[]": "all", "province": 7,
        "publication": "county", "year": year,
    })
    return (f"Barometr Zawodów {year} – {county['name']}", BAROMETER + "/modul/prognozy-na-plakatach?" + params)


def forecast(county, group):
    for rating in FORECAST_LABELS:
        if group in county[rating]:
            return rating
    raise ValueError(f"Brak zweryfikowanej prognozy: {county['name']}, {group}")


def comparison(slug, profile, counties, year, first=PIASECZNO):
    other = WARSAW if first == PIASECZNO else PIASECZNO
    rows = []
    for area in (first, other):
        county = counties[area]
        rating = FORECAST_LABELS[forecast(county, profile["group"])]
        rows.append(((link(county["name"], f"/zawody/{slug}/{area}/"), escape(rating), str(year)), ""))
    return table(("Obszar", "Prognoza", "Rok"), rows, f"Barometr Zawodów – {profile['group'].lower()}")


def profile_page(slug, profile, counties, year):
    name = profile["name"]
    body = paragraph(profile["summary"], "lead") + "<h2>Kwalifikacje i wejście do zawodu</h2>"
    body += paragraph(profile["entry"]) + f"<h2>Popyt na pracowników w {year} r.</h2>"
    body += comparison(slug, profile, counties, year)
    body += paragraph("Barometr Zawodów publikuje prognozę dla całej grupy zawodów w danym powiecie. Oferty można sprawdzić w źródłach lokalnych.", "note")
    body += "<h2>AI i zmiana zawodu</h2>" + links((
        ("Zobacz ekspozycję zadań na generatywną AI", f"/zawody/{slug}/ai/"),
        ("Porównaj kompetencje w pokrewnych rolach", f"/przebranzowienie/{slug}/"),
        ("Praca w powiecie piaseczyńskim", f"/praca/{PIASECZNO}/"),
        ("Praca w Warszawie", f"/praca/{WARSAW}/"),
    ))
    sources = (*profile["sources"], KZIS, *(barometer_source(c, year) for c in counties.values()))
    return page(f"/zawody/{slug}/", name, profile["summary"], body, sources)


def local_profile_page(slug, profile, area, counties, year):
    county = counties[area]
    rating = FORECAST_LABELS[forecast(county, profile["group"])]
    name = profile["name"]
    display_name = "Pielęgniarka" if slug == "pielegniarka" else name
    title = f"{display_name} – {county['name'].lower() if area == PIASECZNO else county['name']}"
    description = f"Prognoza Barometru Zawodów na {year} r. dla grupy „{profile['group']}”. {county['name']} – {rating.lower()}."
    body = paragraph(description, "lead") + comparison(slug, profile, counties, year, area)
    body += paragraph("Deficyt oznacza, że według lokalnych ekspertów osób chętnych do pracy i spełniających wymagania może być mniej niż potrzebują pracodawcy. To prognoza dla grupy zawodów, bez liczby wakatów.", "note")
    body += "<h2>Gdzie szukać pracy</h2>"
    sources = [barometer_source(c, year) for c in counties.values()]
    destinations = [
        (f"Aktualne nabory – {county['name']}", f"/praca/{area}/"),
        (f"Zawody deficytowe – {county['name']}", f"/zawody-deficytowe/{area}/"),
        (f"Profil zawodu – {name.lower()}", f"/zawody/{slug}/"),
    ]
    if slug == "pielegniarka":
        sources.extend((NURSING_MAP, MZ_NURSE, NURSE_OFFERS))
        destinations.append(NURSE_OFFERS)
    body += links(destinations)
    return page(f"/zawody/{slug}/{area}/", title, description, body, sources)


def shortage_page(area, county, year):
    title = f"Zawody deficytowe – {county['name'].lower() if area == PIASECZNO else county['name']}"
    large = county["large_deficit"]
    regular = county["deficit"]
    description = f"Prognoza na {year} r. obejmuje {len(large)} grup z dużym deficytem i {len(regular)} grup z deficytem poszukujących pracy."
    group_paths = {
        profile["group"]: f"/zawody/{slug}/{area}/" for slug, profile in PROFILES.items()
    }
    body = paragraph(description, "lead")
    for label, groups in (("Duży deficyt", large), ("Deficyt", regular)):
        items = "".join(
            "<li>" + (link(group, group_paths[group]) if group in group_paths else escape(group)) + "</li>"
            for group in groups
        )
        body += f"<h2>{label}</h2><ul>{items}</ul>"
    body += paragraph("Lista obejmuje obie kategorie deficytu z prognozy dla tego obszaru. Liczby odnoszą się do grup zawodowych. Nabory i terminy można sprawdzić w aktualizowanych źródłach lokalnych.", "note")
    body += links((
        (f"Aktualne nabory – {county['name']}", f"/praca/{area}/"),
        ("Porównaj obszary", "/zawody-deficytowe/"),
    ))
    return page(f"/zawody-deficytowe/{area}/", title, description, body, (barometer_source(county, year),))


def exposure_score(value):
    return f"{value:.2f}".replace(".", ",")


def exposure_index(data):
    profile_by_isco = {profile["isco"]: slug for slug, profile in PROFILES.items()}
    rows = []
    for code, label, level, mean, spread, aliases in sorted(data, key=lambda row: (-row[3], row[0])):
        slug = profile_by_isco.get(code)
        group = link(label, f"/zawody/{slug}/ai/") if slug else escape(label)
        attrs = f' data-occupation="{escape(aliases)}" data-exposure="{level}"'
        rows.append(((group, str(code), LEVELS[level], exposure_score(mean), exposure_score(spread)), attrs))
    options = "".join(f'<option value="{value}">{label}</option>' for value, label in LEVELS.items())
    description = f"Sprawdź poziom ekspozycji na generatywną AI dla {len(rows)} wybranych grup zawodów z indeksu ILO–NASK z 2025 r."
    body = paragraph(description, "lead") + """
<div data-exposure-index>
  <form class="filters job-filter" data-exposure-filters hidden>
    <label for="job-search">Zawód lub kod ISCO-08
      <input id="job-search" type="search" placeholder="np. pielęgniarka lub 2221" data-exposure-search>
    </label>
    <label for="job-level">Poziom ekspozycji
      <select id="job-level" data-exposure-level><option value="">Wszystkie poziomy</option>""" + options + """</select>
    </label>
  </form>
  <p class="note" data-exposure-count role="status" aria-live="polite"></p>
  <p class="note" data-exposure-empty hidden>Brak pasujących grup. Zmień frazę lub wybierz inny poziom ekspozycji.</p>
"""
    body += table(("Grupa zawodów", "ISCO-08", "Kategoria", "Średnia", "Odch. stand."), rows, "Indeks ekspozycji na generatywną AI, 2025")
    body += "</div><h2>Jak czytać indeks</h2>" + paragraph(EXPOSURE_NOTE)
    body += paragraph(
        "Tabela zawiera wybór grup czterocyfrowej międzynarodowej klasyfikacji ISCO-08. "
        "Kategoria „Poza progami ekspozycji” odpowiada „Not Exposed” w badaniu. "
        "Wyższy wynik średni może dać inną kategorię przy różnym rozrzucie ocen zadań."
    )
    body += paragraph(ATTRIBUTION, "note") + SCRIPT
    return page("/ai/zawody/", "Zawody a generatywna AI", description, body, (ILO, NASK, ILO_EXPLORER, CC))


def exposure_page(slug, profile, row):
    code, label, level, mean, spread, _ = row
    title = f"{profile['name']} a AI"
    description = f"Ekspozycja na generatywną AI w grupie {code} ISCO-08 – {LEVELS[level].lower()}, według badania ILO–NASK z 2025 r."
    body = paragraph(description, "lead") + (
        f'<dl class="facts"><div><dt>Grupa ISCO-08</dt><dd>{code} · {escape(label)}</dd></div>'
        f"<div><dt>Średni wynik zadań (0–1)</dt><dd>{exposure_score(mean)}</dd></div>"
        f"<div><dt>Odchylenie standardowe</dt><dd>{exposure_score(spread)}</dd></div></dl>"
    )
    body += paragraph(EXPOSURE_NOTE, "note")
    body += "<h2>Przykłady zadań w pracy</h2>"
    for heading, example in profile["ai_examples"]:
        body += f"<h3>{escape(heading)}</h3>" + paragraph(example)
    body += paragraph("Przykłady opisują sposób pracy. Opublikowany wynik i kategoria dotyczą całej grupy zawodów.", "note")
    body += links((
        ("Porównaj grupy zawodów w indeksie", "/ai/zawody/"),
        ("Sprawdź profil zawodu i lokalny rynek", f"/zawody/{slug}/"),
        ("Zobacz pokrewne role", f"/przebranzowienie/{slug}/"),
    ))
    body += paragraph(ATTRIBUTION, "note")
    return page(f"/zawody/{slug}/ai/", title, description, body, (ILO, NASK, ILO_EXPLORER, CC))


def transition_page(slug, profile):
    title = f"Przebranżowienie – {profile['name'].lower()}"
    description = "Porównaj zadania, kompetencje do wykorzystania i kwalifikacje potrzebne w pokrewnych rolach."
    rows = [(tuple(map(escape, transition)), "") for transition in profile["transitions"]]
    body = paragraph(description, "lead")
    body += table(("Rola docelowa", "Wspólne kompetencje", "Do uzupełnienia lub sprawdzenia"), rows, "Pokrewne role i wymagania")
    body += paragraph(
        "Dobór ról opiera się na porównaniu zadań i umiejętności. "
        "Wymagania stanowiska zależą od treści ogłoszenia, a uprawnienia w zawodach regulowanych od przepisów.",
        "note",
    )
    body += links((
        ("Sprawdź profil wyjściowy", f"/zawody/{slug}/"),
        ("Porównaj zawody deficytowe", "/zawody-deficytowe/"),
        ("Przejdź do lokalnych naborów", "/praca/"),
    ))
    return page(
        f"/przebranzowienie/{slug}/", title, description, body,
        (ESCO, KZIS, *profile["sources"], *profile["transition_sources"]),
    )


def vacancy_page(area, county, now):
    title = f"Praca – {county['name'].lower() if area == PIASECZNO else county['name']}"
    description = f"Nabory z terminem składania dokumentów i lokalne źródła ofert pracy. Obszar: {county['name']}."
    rows = []
    any_open = False
    for role, employer, posted, expiry, deadline, url in VACANCIES[area]:
        active = datetime.fromisoformat(expiry) > now
        any_open |= active
        attrs = f' data-vacancy-expiry="{expiry}"' + ("" if active else " hidden")
        published = datetime.fromisoformat(posted).strftime("%d.%m.%Y")
        rows.append(((link(role, url), escape(employer), f'<time datetime="{posted}">{published}</time>', escape(deadline)), attrs))
    body = paragraph(description, "lead") + '<div data-vacancies><h2>Wybrane otwarte nabory</h2>'
    hidden_table = "" if any_open else " hidden"
    hidden_empty = " hidden" if any_open else ""
    body += f'<div data-vacancy-table{hidden_table}>' + table(
        ("Stanowisko", "Pracodawca", "Publikacja", "Termin składania dokumentów"), rows, "Nabory z terminem składania dokumentów",
    ) + "</div>"
    body += f'<p class="note" data-vacancy-empty{hidden_empty}>Terminy wybranych naborów minęły. Nowe ogłoszenia znajdziesz w źródłach poniżej.</p></div>'
    body += paragraph("Lista obejmuje wybrane nabory z ogłoszeń publicznych. Przed wysłaniem dokumentów otwórz ogłoszenie i potwierdź termin oraz sposób składania aplikacji.", "note")
    body += "<h2>Oferty publikowane przez urzędy</h2>" + links(VACANCY_SOURCES[area])
    body += links(((f"Zawody deficytowe – {county['name']}", f"/zawody-deficytowe/{area}/"),))
    body += SCRIPT
    sources = (*VACANCY_SOURCES[area], EPRACA)
    return page(f"/praca/{area}/", title, description, body, sources)


def pages():
    with DATA_PATH.open(encoding="utf-8") as stream:
        data = json.load(stream)
    counties = data["counties"]
    year = data["forecast_year"]
    exposure = data["exposure"]
    exposure_by_code = {row[0]: row for row in exposure}
    now = datetime.now(timezone.utc)
    result = [
        page(
            "/zawody/", "Zawody i rynek pracy",
            "Profile zawodów, lokalne prognozy, aktualne oferty i ekspozycja na generatywną AI.",
            paragraph("Porównaj lokalny popyt na zawody, wymagane kwalifikacje i zadania, na które może wpływać generatywna AI.", "lead")
            + links((
                ("Zawody deficytowe w powiatach", "/zawody-deficytowe/"),
                ("Przegląd ekspozycji zawodów na AI", "/ai/zawody/"),
                ("Przebranżowienie i pokrewne role", "/przebranzowienie/"),
                ("Aktualne nabory według obszaru", "/praca/"),
            ))
            + "<h2>Profile zawodów</h2>"
            + links((profile["name"], f"/zawody/{slug}/") for slug, profile in PROFILES.items()),
        ),
        exposure_index(exposure),
        page(
            "/zawody-deficytowe/", "Zawody deficytowe w powiatach",
            f"Listy zawodów deficytowych według lokalnych prognoz Barometru Zawodów {year}.",
            paragraph(f"Sprawdź, w których grupach zawodowych eksperci przewidują niedobór kandydatów w {year} r.", "lead")
            + links((county["name"], f"/zawody-deficytowe/{area}/") for area, county in counties.items()),
            tuple(barometer_source(county, year) for county in counties.values()),
        ),
        page(
            "/przebranzowienie/", "Przebranżowienie",
            "Porównaj kompetencje, które można przenieść do pokrewnych ról, i sprawdź wymagane kwalifikacje.",
            paragraph("Wybierz obecny zawód, żeby sprawdzić pokrewne role i umiejętności do uzupełnienia.", "lead")
            + links((profile["name"], f"/przebranzowienie/{slug}/") for slug, profile in PROFILES.items()),
            (ESCO, KZIS),
        ),
        page(
            "/praca/", "Aktualne nabory i oferty pracy",
            "Oficjalne źródła ofert pracy i wybrane otwarte nabory w Warszawie i powiecie piaseczyńskim.",
            paragraph("Wybierz miejsce pracy, żeby zobaczyć nabory z terminami i przejść do bieżących ogłoszeń urzędów.", "lead")
            + links((county["name"], f"/praca/{area}/") for area, county in counties.items()),
            (EPRACA,),
        ),
    ]
    for area, county in counties.items():
        result.append(shortage_page(area, county, year))
        result.append(vacancy_page(area, county, now))
    for slug, profile in PROFILES.items():
        result.extend((
            profile_page(slug, profile, counties, year),
            exposure_page(slug, profile, exposure_by_code[profile["isco"]]),
            transition_page(slug, profile),
        ))
        for area in counties:
            result.append(local_profile_page(slug, profile, area, counties, year))
    return result
