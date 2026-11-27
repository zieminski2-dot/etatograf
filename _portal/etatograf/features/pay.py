"""Sourced wage comparisons, statutory rates and calculation tools."""

from decimal import Decimal, ROUND_HALF_UP
from html import escape


COMPARE = "/zarobki/porownania/lidl-biedronka/"
LIDL = "/firmy/lidl/zarobki/"
BIEDRONKA = "/firmy/biedronka/zarobki/"
NURSE = "/budzetowka/ochrona-zdrowia/pielegniarka/"
DOCTOR = "/budzetowka/ochrona-zdrowia/lekarz/"
MILITARY = "/budzetowka/wojsko/"
POLICE = "/budzetowka/policja/"
JUDGES = "/budzetowka/sedziowie/"
BUDGET = "/budzetowka/podwyzki/"
BUDGET_HUB = "/budzetowka/"
IT = "/zarobki/programista/"

LIDL_RATES = (
    "Lidl Polska, polityka wynagrodzeń (odczyt 27.11.2026)",
    "https://kariera.lidl.pl/poznaj-nas/nasza-polityka-wynagrodzen",
)
LIDL_FAQ = (
    "Lidl Polska, FAQ o stawkach i składnikach płacy (odczyt 27.11.2026)",
    "https://kariera.lidl.pl/poznaj-nas/faq-najczesciej-zadawane-pytania",
)
BIEDRONKA_RATES = (
    "Biedronka, strona rekrutacyjna z wynagrodzeniami od 01.01.2026 (odczyt 27.11.2026)",
    "https://pracawbiedronce.pl/wynagrodzenia/",
)
BIEDRONKA_2026 = (
    "Biedronka, komunikat o podwyżkach z 22.12.2025",
    "https://media.biedronka.pl/440618-pracownicy-biedronki-w-nowym-roku-z-rekordowymi-zarobkami-od-5800-zlotych-brutto",
)
BIEDRONKA_2025 = (
    "Biedronka, komunikat o podwyżkach z 20.12.2024",
    "https://media.biedronka.pl/371920-prawie-450-milionow-zlotych-na-noworoczne-podwyzki-dla-pracownikow-biedronki",
)
MINIMUM_2026 = (
    "Rada Ministrów, płaca minimalna od 01.01.2026 (Dz.U. 2025 poz. 1242)",
    "https://eli.gov.pl/eli/DU/2025/1242/ogl",
)
MINIMUM_2027 = (
    "Rada Ministrów, płaca minimalna od 01.01.2027 (Dz.U. 2026 poz. 1213)",
    "https://eli.gov.pl/eli/DU/2026/1213/ogl",
)
HEALTH_ACT = (
    "Ustawa o najniższym wynagrodzeniu zasadniczym w podmiotach leczniczych, art. 3a i załącznik (Dz.U. 2022 poz. 2139)",
    "https://eli.gov.pl/api/acts/DU/2022/2139/text.pdf",
)
GUS_YEAR_2025 = (
    "GUS, przeciętne wynagrodzenie w gospodarce narodowej w 2025 r., 09.02.2026",
    "https://stat.gov.pl/sygnalne/komunikaty-i-obwieszczenia/lista-komunikatow-i-obwieszczen/komunikat-w-sprawie-przecietnego-wynagrodzenia-w-gospodarce-narodowej-w-2025-r-%2C273%2C13.html",
)
GUS_YEAR_2024 = (
    "GUS, przeciętne wynagrodzenie w gospodarce narodowej w 2024 r., 11.02.2025",
    "https://stat.gov.pl/sygnalne/komunikaty-i-obwieszczenia/lista-komunikatow-i-obwieszczen/komunikat-w-sprawie-przecietnego-wynagrodzenia-w-gospodarce-narodowej-w-2024-r-%2C273%2C12.html",
)
BUDGET_2026 = (
    "Ustawa budżetowa na 2026 r. z 09.01.2026, art. 9 (Dz.U. 2026 poz. 62)",
    "https://eli.gov.pl/eli/DU/2026/62/ogl",
)
BUDGET_2025 = (
    "Ustawa budżetowa na 2025 r. z 09.01.2025, art. 9 (Dz.U. 2025 poz. 63)",
    "https://eli.gov.pl/eli/DU/2025/63/ogl",
)

HEALTH_BASIS = Decimal("8903.56")
HEALTH_PREVIOUS_BASIS = Decimal("8181.72")
SCRIPT = '<script src="/pay-compare.js" defer></script>'


def _number(value, places=0):
    return f"{value:,.{places}f}".replace(",", "\u00a0").replace(".", ",")


def _money(value, places=0):
    return f"{_number(value, places)} zł"


def _range(low, high):
    return f"{_number(low)}–{_money(high)}"


def _multiply(base, factor):
    return (base * Decimal(factor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _table(caption, headers, rows):
    columns = "".join(f'<th scope="col">{escape(label)}</th>' for label in headers)
    body = []
    for label, *cells in rows:
        other_cells = "".join(f"<td>{escape(str(cell))}</td>" for cell in cells)
        body.append(f'<tr><th scope="row">{escape(str(label))}</th>{other_cells}</tr>')
    return (
        '<div class="table-scroll"><table class="data-table">'
        f"<caption>{escape(caption)}</caption><thead><tr>{columns}</tr></thead>"
        f'<tbody>{"".join(body)}</tbody></table></div>'
    )


def _links(*items):
    links = "".join(f'<li><a href="{escape(path)}">{escape(label)}</a></li>' for label, path in items)
    return f'<ul class="link-list">{links}</ul>'


def _page(path, title, description, body, sources):
    return dict(path=path, title=title, description=description, section="zarobki", body=body, sources=sources)


def _retail_compare():
    table = _table(
        "Wynagrodzenie w sklepie w 2026 r. według danych pracodawców",
        ("Składnik lub etap pracy", "Lidl", "Biedronka"),
        (
            ("Stanowisko", "Pracownik sklepu", "Sprzedawca-kasjer"),
            ("Widełki na start", f"{_range(5600, 6300)} brutto/mies.", f"{_range(5300, 5650)} brutto/mies."),
            ("Co zawierają widełki", "Podstawa, premia za obecność i ekwiwalenty za odzież", "Podstawa i nagroda za obecność"),
            ("Premia wynikowa ponad widełki", "Brak kwoty dla tej roli w przywołanym FAQ", "Do 500 zł brutto/mies. według komunikatu"),
            ("Na start po doliczeniu pełnej premii wynikowej", "Brak opublikowanej kwoty", f"{_range(5800, 6150)} brutto/mies."),
            ("Podwyżki stażowe", "Po roku i po dwóch latach", "Po roku i po trzech latach"),
        ),
    )
    controls = "".join(
        f'<fieldset><legend>{company}</legend>'
        f'<p><label for="{key}-base">Podstawa brutto</label> '
        f'<input id="{key}-base" name="{key}-base" type="number" min="0" max="1000000" step="0.01" required></p>'
        f'<p><label for="{key}-extras">Premia za obecność i inne miesięczne dodatki brutto</label> '
        f'<input id="{key}-extras" name="{key}-extras" type="number" min="0" max="1000000" step="0.01" value="0" required></p>'
        f'<p><label for="{key}-bonus">Premia wynikowa brutto</label> '
        f'<input id="{key}-bonus" name="{key}-bonus" type="number" min="0" max="1000000" step="0.01" value="0" required></p>'
        '</fieldset>'
        for key, company in (("lidl", "Lidl"), ("biedronka", "Biedronka"))
    )
    return _page(
        COMPARE,
        "Zarobki w Lidlu i Biedronce w 2026 roku",
        "Porównaj stawki pracowników sklepów, premie i podwyżki stażowe. Kalkulator pokazuje różnicę między dwiema ofertami pracy.",
        f"""
        <p class="lead">Na początku pracy Lidl podaje 5&nbsp;600–6&nbsp;300 zł brutto miesięcznie,
        a Biedronka 5&nbsp;300–5&nbsp;650 zł brutto miesięcznie. Obie sieci liczą do tych widełek
        składnik za obecność. Biedronka podaje też premię wynikową do 500 zł brutto miesięcznie.</p>
        {table}
        <p>Dolna granica publikowanych widełek Lidla jest wyższa o 300 zł, a górna o 650 zł.
        Widełki nakładają się w przedziale 5&nbsp;600–5&nbsp;650 zł. To zestawienie ogólnopolskich
        deklaracji, więc przy porównaniu dwóch sklepów sprawdź lokalizację, wymiar etatu
        i kwotę podstawy wpisaną do umowy.</p>
        <h2>Porównaj dwie konkretne oferty</h2>
        <p>Wpisz składniki brutto za miesiąc przy tym samym wymiarze etatu. Jeśli oferta zawiera
        już premię za obecność albo inne dodatki w jednej kwocie, poproś o rozbicie przed wpisaniem danych.
        Do wyniku rocznego przyjmujemy 12 miesięcy z takimi samymi składnikami.</p>
        <noscript><p>Porównywarka wymaga JavaScriptu. Tabela pozostaje dostępna powyżej.</p></noscript>
        <form data-pay-tool="retail" hidden>
        {controls}
        <button type="submit">Porównaj oferty</button>
        <p><output name="result" aria-live="polite"></output></p>
        </form>
        <h2>Wynagrodzenia według stanowiska</h2>
        {_links(("Lidl – sklepy i magazyny", LIDL), ("Biedronka – stawki i premie", BIEDRONKA))}
        {SCRIPT}
        """,
        [LIDL_FAQ, BIEDRONKA_RATES, BIEDRONKA_2026],
    )


def _lidl():
    table = _table(
        "Stawki rekrutacyjne Lidla w Polsce, odczyt 27.11.2026",
        ("Stanowisko i staż", "Wynagrodzenie brutto miesięcznie"),
        (
            ("Pracownik sklepu, na start", _range(5600, 6300)),
            ("Pracownik magazynu przy kompletacji towaru, na start", _range(6000, 7000)),
        ),
    )
    return _page(
        LIDL,
        "Zarobki w Lidlu w 2026 roku",
        "Ile zarabia pracownik sklepu i magazynu w Lidlu? Sprawdź widełki na start, warunki premii za obecność i podwyżki stażowe.",
        f"""
        <p class="lead">Lidl podaje 5&nbsp;600–6&nbsp;300 zł brutto miesięcznie na początku pracy w sklepie.
        Dla osoby kompletującej towar w magazynie podaje 6&nbsp;000–7&nbsp;000 zł brutto miesięcznie.</p>
        {table}
        <h2>Podstawa, premia i odzież robocza</h2>
        <p>Według FAQ Lidla widełki obejmują wynagrodzenie zasadnicze, premię za obecność
        oraz ekwiwalenty za używanie i pranie odzieży roboczej. W ogólnopolskim zestawieniu
        firma podaje kwotę łączną. Wysokość stawki zależy od lokalizacji.</p>
        <h2>Podwyżki po roku i po dwóch latach</h2>
        <p>Lidl deklaruje wzrost wynagrodzenia po roku i po dwóch latach pracy w sklepie
        oraz przy kompletowaniu towaru w magazynie. Firma określa zasady wzrostu w umowie.
        W ogłoszeniu nr 766668 o pracy na pełnym etacie w Redzie widełki wynosiły
        5&nbsp;700–6&nbsp;100 zł brutto miesięcznie. Odczyt z 27 listopada 2026 r. pokazuje
        przykład stawki w jednej lokalizacji.</p>
        {_links(("Porównaj Lidl i Biedronkę", COMPARE), ("Zarobki w Biedronce", BIEDRONKA))}
        """,
        [
            LIDL_RATES, LIDL_FAQ,
            ("Lidl Polska, pełny etat w sklepie w Redzie, oferta nr 766668 (odczyt 27.11.2026)",
             "https://kariera.lidl.pl/praca/pracownik-pracowniczka-sklepu-pelny-etat-reda-766668"),
        ],
    )


def _biedronka():
    table = _table(
        "Stawki rekrutacyjne Biedronki od 1 stycznia 2026 r.",
        ("Stanowisko i staż", "Stawka brutto miesięcznie", "Składniki zmienne"),
        (
            ("Sprzedawca-kasjer i sprzedawca lady tradycyjnej, na start", _range(5300, 5650), "Nagroda za obecność w widełkach"),
            ("Sprzedawca-kasjer i sprzedawca lady tradycyjnej, ponad 3 lata", _range(5450, 5900), "Nagroda za obecność w widełkach"),
            ("Magazynier, na start", "od 5 500 zł", "Nagroda za obecność w stawce"),
            ("Zastępca kierownika sklepu, na start", "od 5 950 zł", "do 7 050 zł z pełnymi składnikami zmiennymi według komunikatu"),
            ("Kierownik sklepu, na start", "od 7 450 zł", "do 9 250 zł z pełnymi składnikami zmiennymi według komunikatu"),
        ),
    )
    return _page(
        BIEDRONKA,
        "Zarobki w Biedronce w 2026 roku",
        "Sprawdź wynagrodzenie sprzedawcy-kasjera, magazyniera i kierownika Biedronki od stycznia 2026 r. oraz warunki premii.",
        f"""
        <p class="lead">Sprzedawca-kasjer w Biedronce na start ma 5&nbsp;300–5&nbsp;650 zł brutto miesięcznie
        z nagrodą za obecność. Po ponad trzech latach stażu firma podaje 5&nbsp;450–5&nbsp;900 zł brutto
        miesięcznie. Premia wynikowa może sięgać 500 zł brutto miesięcznie.</p>
        {table}
        <h2>Kiedy można otrzymać premię?</h2>
        <p>Poziom premii zależy od realizacji budżetu i procedur operacyjnych. Przy pełnej premii
        500 zł widełki dla początkującego sprzedawcy-kasjera rosną do 5&nbsp;800–6&nbsp;150 zł,
        a dla osoby po ponad trzech latach do 5&nbsp;950–6&nbsp;400 zł brutto miesięcznie.
        Firma podaje podwyżki stażowe po roku oraz po trzech latach.</p>
        <h2>Archiwum 2025</h2>
        <p>Od stycznia 2025 r. firma ogłaszała 5&nbsp;150–5&nbsp;500 zł brutto miesięcznie
        dla początkującego sprzedawcy-kasjera i 5&nbsp;300–5&nbsp;750 zł po ponad trzech latach.
        W odrębnym komunikacie opisywała potencjalną miesięczną premię przed podwojeniem do 500 zł w 2026 r.</p>
        {_links(("Porównaj Lidl i Biedronkę", COMPARE), ("Zarobki w Lidlu", LIDL))}
        """,
        [BIEDRONKA_RATES, BIEDRONKA_2026, BIEDRONKA_2025],
    )


def _health_table(groups):
    return _table(
        "Najniższe wynagrodzenie zasadnicze brutto miesięcznie na pełnym etacie",
        ("Grupa i kwalifikacje wymagane na stanowisku", "Współczynnik", "01.07.2025–30.06.2026", "Od 01.07.2026"),
        (
            (label, _number(Decimal(factor), 2), _money(_multiply(HEALTH_PREVIOUS_BASIS, factor), 2),
             _money(_multiply(HEALTH_BASIS, factor), 2))
            for label, factor in groups
        ),
    )


def _health_calculator(groups):
    options = "".join(f'<option value="{factor}">{escape(label)}</option>' for label, factor in groups)
    return f"""
    <h2>Oblicz minimum dla swojego wymiaru etatu</h2>
    <p>Wybierz grupę i podaj wymiar czasu pracy jako procent pełnego etatu.
    Podstawę GUS mnożymy przez współczynnik grupy i ułamek etatu, a wynik zaokrąglamy do grosza.</p>
    <noscript><p>Kalkulator wymaga JavaScriptu. Kwoty na pełnym etacie są w tabeli powyżej.</p></noscript>
    <form data-pay-tool="health" hidden>
      <p><label for="health-group">Grupa zawodowa</label>
      <select id="health-group" name="group">{options}</select></p>
      <p><label for="health-basis">Okres</label>
      <select id="health-basis" name="basis">
        <option value="{HEALTH_BASIS}">Od 1 lipca 2026 r.</option>
        <option value="{HEALTH_PREVIOUS_BASIS}">Od 1 lipca 2025 do 30 czerwca 2026 r.</option>
      </select></p>
      <p><label for="health-fte">Wymiar etatu (%)</label>
      <input id="health-fte" name="fte" type="number" min="0.01" max="100" step="0.01" value="100" required></p>
      <button type="submit">Oblicz minimum</button>
      <p><output name="result" aria-live="polite"></output></p>
    </form>
    {SCRIPT}
    """


def _nurse():
    groups = (
        ("2. Magister pielęgniarstwa i wymagana specjalizacja", "1.29"),
        ("5. Wymagany magister, licencjat ze specjalizacją albo wykształcenie średnie ze specjalizacją", "1.02"),
        ("6. Wymagany licencjat albo wykształcenie średnie bez specjalizacji", "0.94"),
    )
    return _page(
        NURSE,
        "Minimalne wynagrodzenie pielęgniarki od lipca 2026 roku",
        "Płaca zasadnicza w grupach 2, 5 i 6 według wymaganych kwalifikacji. Sprawdź kwoty od lipca 2026 i oblicz minimum dla części etatu.",
        f"""
        <p class="lead">Od 1 lipca 2026 r. najniższe wynagrodzenie zasadnicze pielęgniarki
        na pełnym etacie wynosi od 8&nbsp;369,35 do 11&nbsp;485,59 zł brutto miesięcznie.
        Wysokość minimum zależy od kwalifikacji wymaganych na zajmowanym stanowisku.</p>
        {_health_table(groups)}
        <h2>Jak ustalić grupę i kwotę?</h2>
        <p>Sprawdź wymagania dla zajmowanego stanowiska w dokumentacji podmiotu leczniczego
        i zestaw je z załącznikiem do ustawy. Od 1 lipca 2026 r. podstawą obliczeń jest
        8&nbsp;903,56 zł, czyli przeciętne wynagrodzenie za 2025 r. według GUS.
        Dla poprzedniego okresu podstawą było 8&nbsp;181,72 zł.</p>
        <p>Kwoty dotyczą wynagrodzenia zasadniczego w stosunku pracy w podmiocie leczniczym.
        Dodatki za pracę zmianową, nocną i inne składniki wypłaty rozlicza się odrębnie.</p>
        {_health_calculator(groups)}
        {_links(("Minimalne wynagrodzenie lekarza i rezydenta", DOCTOR), ("Płace w sektorze publicznym", BUDGET_HUB))}
        """,
        [HEALTH_ACT, GUS_YEAR_2025, GUS_YEAR_2024],
    )


def _doctor():
    groups = (
        ("1. Lekarz lub lekarz dentysta ze specjalizacją", "1.45"),
        ("3. Lekarz lub lekarz dentysta bez specjalizacji", "1.19"),
    )
    residents = _table(
        "Płaca zasadnicza rezydentów od 1 lipca 2026 r., brutto za miesiąc",
        ("Dziedzina", "Pierwsze dwa lata rezydentury", "Po dwóch latach rezydentury"),
        (
            ("Priorytetowa według § 1 rozporządzenia", "11 654,76 zł", "12 714,29 zł"),
            ("Pozostałe dziedziny według § 2", "10 595,24 zł", "10 913,10 zł"),
        ),
    )
    return _page(
        DOCTOR,
        "Minimalne wynagrodzenie lekarza od lipca 2026 roku",
        "Stawki zasadnicze lekarzy i lekarzy dentystów, kwota dla stażysty i tabela płac rezydentów w 2026 roku.",
        f"""
        <p class="lead">Od 1 lipca 2026 r. ustawowe minimum zasadnicze na pełnym etacie
        to 12&nbsp;910,16 zł brutto miesięcznie dla lekarza lub lekarza dentysty ze specjalizacją
        oraz 10&nbsp;595,24 zł dla lekarza lub lekarza dentysty bez specjalizacji.</p>
        {_health_table(groups)}
        <p>Podstawą jest przeciętne wynagrodzenie w gospodarce narodowej w 2025 r. w wysokości
        8&nbsp;903,56 zł. Stawki dotyczą wynagrodzenia zasadniczego w stosunku pracy
        w podmiocie leczniczym. Dyżury, dodatki i stawki kontraktowe rozlicza się według odrębnych zasad.</p>
        <h2>Staż podyplomowy</h2>
        <p>Minister Zdrowia ogłosił stawkę 8&nbsp;458 zł brutto miesięcznie dla lekarza i lekarza dentysty
        stażysty od lipca 2026 r. Do końca czerwca 2026 r. miesięczna stawka wynosiła 7&nbsp;773 zł.</p>
        <h2>Wynagrodzenia w rezydenturze</h2>
        <p>Rozporządzenie Ministra Zdrowia z 25 czerwca 2026 r. określa podstawy według dziedziny
        i okresu zatrudnienia w trybie rezydentury. Listę dziedzin i przepis przejściowy dotyczący
        ortodoncji znajdziesz w rozporządzeniu.</p>
        {residents}
        {_health_calculator(groups)}
        {_links(("Minimalne wynagrodzenie pielęgniarki", NURSE), ("Płace w sektorze publicznym", BUDGET_HUB))}
        """,
        [
            HEALTH_ACT, GUS_YEAR_2025, GUS_YEAR_2024,
            ("Ministerstwo Zdrowia, stawki stażystów, obwieszczenie z 20.03.2026",
             "https://www.gov.pl/web/zdrowie/obwieszczenie-ministra-zdrowia-w-sprawie-wysokosci-zasadniczego-wynagrodzenia-miesiecznego-lekarza-stazysty-i-lekarza-dentysty-stazysty5"),
            ("Rozporządzenie Ministra Zdrowia o wynagrodzeniach rezydentów z 25.06.2026 (Dz.U. 2026 poz. 856)",
             "https://eli.gov.pl/eli/DU/2026/856"),
        ],
    )


def _military():
    groups = (
        ("0", 6300, 6500), ("1", 6510, 6710), ("1A", 6830, 7040), ("2", 7250, 7470),
        ("3", 7350, 7570), ("4", 7460, 7690), ("5", 7560, 7790), ("6", 7670, 7900),
        ("7", 7770, 8000), ("8", 8190, 8440), ("9", 8300, 8550), ("10", 8400, 8650),
        ("11", 8820, 9090), ("12", 8930, 9200), ("12A", 9030, 9300), ("13", 9140, 9410),
        ("13A", 9240, 9520), ("13B", 9350, 9630), ("14", 9560, 9850), ("14A", 9660, 9950),
        ("14B", 9870, 10170), ("14C", 10080, 10380), ("15", 10500, 10820), ("15A", 10710, 11030),
        ("15B", 10920, 11250), ("15C", 11450, 11790), ("16", 12180, 12550),
        ("16A", 12710, 13090), ("16B", 13230, 13630), ("16C", 13860, 14280),
        ("17", 14810, 15250), ("17A", 15230, 15690), ("17B", 15750, 16220),
        ("18", 16380, 16870), ("18A", 16910, 17420), ("18B", 17540, 18070),
        ("19", 18270, 18820), ("19A", 18900, 19470), ("19B", 19530, 20120), ("20", 21950, 22610),
    )

    table = _table(
        "Miesięczne uposażenie zasadnicze żołnierzy zawodowych, kwoty brutto",
        ("Grupa uposażenia", "Od 1.01.2026", "2025 — archiwum", "Zmiana"),
        ((group, _money(current), _money(prior), f"+{_money(current - prior)}")
         for group, prior, current in groups),
    )
    return _page(
        MILITARY,
        "Uposażenie żołnierza zawodowego w 2026 roku",
        "Tabela wszystkich grup uposażenia żołnierzy zawodowych od stycznia 2026 r. wraz z porównaniem do stawek z 2025 roku.",
        f"""
        <p class="lead">Od 1 stycznia 2026 r. uposażenie zasadnicze żołnierza zawodowego
        wynosi od 6&nbsp;500 zł brutto miesięcznie w grupie 0 do 22&nbsp;610 zł w grupie 20.
        W grupie 0 podstawa wzrosła o 200 zł w porównaniu z 2025 r.</p>
        <p>Rozporządzenie MON z lutego 2026 r. ustala kwoty według grupy uposażenia.
        Przy sprawdzaniu konkretnego stanowiska odczytaj jego grupę z dokumentów służbowych.
        Tabela pokazuje podstawę. Dodatki oraz dodatkowe uposażenie roczne mają własne zasady.</p>
        {table}
        {_links(("Uposażenie w Policji", POLICE), ("Podwyżki w państwowej sferze budżetowej", BUDGET))}
        """,
        [
            ("Rozporządzenie MON o stawkach żołnierzy zawodowych z 20.02.2026 (Dz.U. 2026 poz. 212)",
             "https://eli.gov.pl/eli/DU/2026/212/ogl"),
            ("Archiwum: rozporządzenie MON o stawkach z 21.03.2025 (Dz.U. 2025 poz. 369)",
             "https://eli.gov.pl/eli/DU/2025/369/ogl"),
            ("MON, jednolity tekst rozporządzenia o dodatkach z 20.04.2026 (Dz.U. 2026 poz. 611)",
             "https://eli.gov.pl/eli/DU/2026/611/ogl"),
        ],
    )


def _police():
    table = _table(
        "Miesięczne uposażenie w przykładach rekrutacyjnych Policji, 2026 r.",
        ("Etap służby i wariant", "Brutto", "Netto przed ukończeniem 26 lat", "Netto po ukończeniu 26 lat"),
        (
            ("Kursant, bez dodatku stołecznego", "6 498,70 zł", "5 913,82 zł", "5 463,82 zł"),
            ("Kursant, z dodatkiem stołecznym", "7 210,30 zł", "6 561,37 zł", "6 026,37 zł"),
            ("Po szkoleniu, bez dodatku stołecznego", "6 966,50 zł", "6 339,51 zł", "5 833,51 zł"),
            ("Po szkoleniu, oddział prewencji bez dodatku stołecznego", "7 466,50 zł", "6 794,51 zł", "6 228,51 zł"),
            ("Po szkoleniu, z dodatkiem stołecznym", "7 678,10 zł", "6 987,07 zł", "6 396,07 zł"),
            ("Po szkoleniu, oddział prewencji z dodatkiem stołecznym", "8 178,10 zł", "7 422,07 zł", "6 791,07 zł"),
        ),
    )
    return _page(
        POLICE,
        "Zarobki w Policji w 2026 roku",
        "Ile zarabia kursant i policjant po szkoleniu? Przykłady brutto i netto według oficjalnej tabeli rekrutacyjnej.",
        f"""
        <p class="lead">W przykładzie Policji bez dodatku stołecznego miesięczne uposażenie
        kursanta wynosi 6&nbsp;498,70 zł brutto, a policjanta po szkoleniu 6&nbsp;966,50 zł brutto.
        Kwoty netto zależą m.in. od wieku i przyjętych rozliczeń.</p>
        {table}
        <p class="note">Kwoty przepisano z tabeli PDF Policji z lutego 2026 r. Portal rekrutacyjny
        w podsumowaniu pokazuje inną górną kwotę netto dla policjanta przed ukończeniem 26 lat.
        W tabeli zachowujemy kwotę z rozpisanego wariantu w PDF.</p>
        <h2>Grupa zaszeregowania, stopień i dodatki</h2>
        <p>Kwota bazowa dla funkcjonariuszy w ustawie budżetowej na 2026 r. wynosi 2&nbsp;259,01 zł.
        Wysokość uposażenia zasadniczego policjanta zależy od grupy stanowiska i wysługi lat.
        Dodatek za stopień i inne składniki uposażenia mają osobne podstawy.
        W zestawieniu widać także wpływ dodatku stołecznego i służby w oddziale prewencji.</p>
        <h2>Świadczenie mieszkaniowe</h2>
        <p>Portal Policji wskazuje 900–1&nbsp;800 zł miesięcznie dla funkcjonariuszy w służbie
        przygotowawczej i stałej. Tabela powyżej pokazuje kwoty uposażenia z osobnego zestawienia
        rekrutacyjnego.</p>
        {_links(("Uposażenie żołnierza zawodowego", MILITARY), ("Podwyżki w państwowej sferze budżetowej", BUDGET))}
        """,
        [
            ("Policja, tabela rekrutacyjna z uposażeniem brutto i netto (luty 2026)",
             "https://praca.policja.pl/download/342/424951/zarobki-policjanta-20260211.pdf"),
            ("Policja, portal rekrutacyjny o uposażeniu i świadczeniu mieszkaniowym (odczyt 27.11.2026)",
             "https://praca.policja.pl/rdp/zarobki/33353,Zarobki.html"),
            ("Rozporządzenie MSWiA o uposażeniu policjantów z 06.12.2001, z późn. zm. (Dz.U. 2001 poz. 1732)",
             "https://eli.gov.pl/eli/DU/2001/1732/ogl"),
            BUDGET_2026,
        ],
    )


def _judges():
    base = Decimal("8748.63")
    prior = Decimal("8038.41")
    factored = (
        ("Rejonowy • pierwsza", "2.05"), ("Rejonowy • druga", "2.17"),
        ("Rejonowy • trzecia", "2.28"), ("Rejonowy • czwarta", "2.36"),
        ("Rejonowy • piąta", "2.50"), ("Okręgowy • czwarta", "2.36"),
        ("Okręgowy • piąta", "2.50"), ("Okręgowy • szósta", "2.65"),
        ("Okręgowy • siódma", "2.75"), ("Okręgowy • ósma", "2.92"),
        ("Apelacyjny • siódma", "2.75"), ("Apelacyjny • ósma", "2.92"),
        ("Apelacyjny • dziewiąta", "3.12"), ("Apelacyjny • dziesiąta", "3.23"),
    )
    table = _table(
        "Wynagrodzenie zasadnicze sędziów sądów powszechnych, brutto za miesiąc",
        ("Sąd i stawka", "Mnożnik", "2026", "2025 — archiwum"),
        ((label, _number(Decimal(factor), 2), _money(_multiply(base, factor), 2),
          _money(_multiply(prior, factor), 2)) for label, factor in factored),
    )
    return _page(
        JUDGES,
        "Wynagrodzenia sędziów sądów powszechnych w 2026 roku",
        "Tabela stawek zasadniczych w sądach rejonowych, okręgowych i apelacyjnych. Mnożniki oraz podstawy GUS dla 2026 i 2025 roku.",
        f"""
        <p class="lead">Podstawa do obliczenia wynagrodzeń sędziów sądów powszechnych w 2026 r.
        wynosi 8&nbsp;748,63 zł. Pierwsza stawka sądu rejonowego to
        {_money(_multiply(base, "2.05"), 2)} brutto miesięcznie przy mnożniku 2,05.</p>
        {table}
        <h2>Jak działa mnożnik?</h2>
        <p>Art. 91 Prawa o ustroju sądów powszechnych odwołuje się do przeciętnego wynagrodzenia
        za drugi kwartał poprzedniego roku. Jeżeli ta kwota jest niższa niż za analogiczny kwartał jeszcze
        wcześniejszego roku, ustawa utrzymuje dotychczasową podstawę. W 2025 r. podstawa wynosiła
        8&nbsp;038,41 zł, a na 2026 r. wzrosła o 710,22 zł.</p>
        <p>Stawka wynika ze stanowiska i zasad określonych w ustawie. Dodatek za długoletnią pracę
        i dodatki funkcyjne liczy się oddzielnie od wynagrodzenia zasadniczego.</p>
        {_links(("Podwyżki w państwowej sferze budżetowej", BUDGET), ("Płace w sektorze publicznym", BUDGET_HUB))}
        """,
        [
            ("Prawo o ustroju sądów powszechnych, art. 91, art. 91a i załącznik (Dz.U. 2024 poz. 334 z późn. zm.)",
             "https://eli.gov.pl/api/acts/DU/2024/334/text/U/D20240334Lj.pdf"),
            ("GUS, przeciętne wynagrodzenie w II kwartale 2025 r., 08.08.2025",
             "https://stat.gov.pl/sygnalne/komunikaty-i-obwieszczenia/lista-komunikatow-i-obwieszczen/komunikat-w-sprawie-przecietnego-wynagrodzenia-w-drugim-kwartale-2025-r-%2C271%2C49.html"),
            ("GUS, przeciętne wynagrodzenie w II kwartale 2024 r., 09.08.2024",
             "https://stat.gov.pl/sygnalne/komunikaty-i-obwieszczenia/lista-komunikatow-i-obwieszczen/komunikat-w-sprawie-przecietnego-wynagrodzenia-w-drugim-kwartale-2024-roku%2C271%2C45.html"),
        ],
    )


def _budget():
    history = _table(
        "Średnioroczny wskaźnik wzrostu wynagrodzeń w państwowej sferze budżetowej",
        ("Rok", "Wskaźnik", "Zmiana", "Status"),
        (
            ("2027", "103,0%", "+3,0%", "Projekt budżetu po sprawozdaniu Komisji Finansów Publicznych"),
            ("2026", "103,0%", "+3,0%", "Ustawa budżetowa, art. 9"),
            ("2025", "105,0%", "+5,0%", "Archiwum ustawy budżetowej, art. 9"),
        ),
    )
    minimum = _table(
        "Ogólnokrajowe stawki minimalne",
        ("Od kiedy", "Umowa o pracę na pełnym etacie, brutto/mies.", "Objęte ustawą umowy cywilnoprawne, brutto/godz."),
        (
            ("1 stycznia 2026 r.", "4 806 zł", "31,40 zł"),
            ("1 stycznia 2027 r.", "4 950 zł", "32,30 zł"),
        ),
    )
    return _page(
        BUDGET,
        "Podwyżki w budżetówce w 2026 i 2027 roku",
        "Wskaźnik płac z ustawy budżetowej na 2026 rok, propozycja na 2027 rok oraz kalkulator płacy minimalnej.",
        f"""
        <p class="lead">Ustawa budżetowa na 2026 r. wskazuje 103,0%, czyli wzrost o 3,0%
        dla państwowej sfery budżetowej. Projekt budżetu na 2027 r. również przewiduje 103,0%.
        Taki wskaźnik zawiera projekt w sprawozdaniu Komisji Finansów Publicznych
        z 18 listopada 2026 r.</p>
        {history}
        <p>Wskaźnik opisuje wzrost wynagrodzeń w skali państwowej sfery budżetowej.
        Zmiana indywidualnej pensji zależy od przepisów dla danej grupy i od decyzji płacowych
        pracodawcy. Medycy, sędziowie i służby mundurowe mają własne mechanizmy ustalania stawek.</p>
        <h2>Płaca minimalna w całej gospodarce</h2>
        <p>Rozporządzenie Rady Ministrów od 1 stycznia 2027 r. ustala minimum 4&nbsp;950 zł
        brutto miesięcznie na pełnym etacie oraz 32,30 zł brutto za godzinę w umowach objętych
        ustawową stawką godzinową. Do końca 2026 r. obowiązują stawki 4&nbsp;806 zł i 31,40 zł.</p>
        {minimum}
        <h2>Oblicz płacę minimalną dla części etatu</h2>
        <p>Wybierz rok i wpisz procent pełnego etatu w rozliczanym miesiącu. Jeżeli ustalasz proporcję
        według godzin, podziel liczbę godzin wynikającą z harmonogramu przez liczbę godzin pełnego
        etatu w tym miesiącu. Wynik dotyczy miesięcznego minimum brutto przy umowie o pracę.</p>
        <noscript><p>Kalkulator wymaga JavaScriptu. Pełne stawki są w tabeli powyżej.</p></noscript>
        <form data-pay-tool="minimum" hidden>
          <p><label for="minimum-year">Rok</label>
          <select id="minimum-year" name="basis">
            <option value="4806">2026</option>
            <option value="4950">2027</option>
          </select></p>
          <p><label for="minimum-fte">Wymiar etatu (%)</label>
          <input id="minimum-fte" name="fte" type="number" min="0.01" max="100" step="0.01" value="100" required></p>
          <button type="submit">Oblicz minimum</button>
          <p><output name="result" aria-live="polite"></output></p>
        </form>
        <h2>Stawki w poszczególnych grupach</h2>
        {_links(("Pielęgniarki", NURSE), ("Lekarze", DOCTOR), ("Wojsko", MILITARY), ("Policja", POLICE), ("Sędziowie", JUDGES))}
        {SCRIPT}
        """,
        [
            BUDGET_2026, BUDGET_2025,
            ("Ministerstwo Finansów, propozycja wskaźnika na 2027 r. z 10.06.2026",
             "https://www.gov.pl/web/finanse/rzad-przyjal-propozycje-sredniorocznych-wskaznikow-wzrostu-wynagrodzen-w-panstwowej-sferze-budzetowej-na-2027-rok"),
            ("Sejm, rządowy projekt ustawy budżetowej na 2027 r. (druk 3150)",
             "https://www.sejm.gov.pl/sejm10.nsf/druk.xsp?nr=3150"),
            ("Sejm, sprawozdanie Komisji Finansów Publicznych z 18.11.2026, art. 9 projektu (druk 3387)",
             "https://api.sejm.gov.pl/sejm/term10/prints/3387/3387.pdf"),
            ("Ustawa o minimalnym wynagrodzeniu za pracę, art. 8 i 8a (Dz.U. 2024 poz. 1773)",
             "https://eli.gov.pl/api/acts/DU/2024/1773/text/T/D20241773L.pdf"),
            MINIMUM_2026, MINIMUM_2027,
        ],
    )


def _budget_hub():
    return _page(
        BUDGET_HUB,
        "Wynagrodzenia w sektorze publicznym",
        "Sprawdź ustawowe minima w ochronie zdrowia, stawki służb i sądów oraz wskaźnik podwyżek w budżetówce.",
        f"""
        <p class="lead">Porównaj stawki obowiązujące w 2026 r. według zawodu, grupy uposażenia
        albo mnożnika. Każda tabela pokazuje okres oraz to, jakie składniki obejmują kwoty.</p>
        <h2>Ochrona zdrowia</h2>
        {_links(("Pielęgniarka i kalkulator minimum dla części etatu", NURSE), ("Lekarz, stażysta i rezydent", DOCTOR))}
        <h2>Służby mundurowe</h2>
        {_links(("Żołnierze zawodowi – tabela grup uposażenia", MILITARY), ("Policja – uposażenie w trakcie i po szkoleniu", POLICE))}
        <h2>Sądy i podwyżki</h2>
        {_links(("Sędziowie sądów powszechnych – stawki i mnożniki", JUDGES), ("Wskaźnik budżetowy i płaca minimalna", BUDGET))}
        """,
        [],
    )


def _programmer():
    table = _table(
        "Programowanie w Polsce, mediany krańców widełek w ogłoszeniach No Fluff Jobs w 2025 r.",
        ("Specjalizacja", "Umowa o pracę, brutto/mies.", "B2B, netto na fakturze/mies., bez VAT"),
        (
            ("Backend", _range(15100, 22000), _range(20160, 25200)),
            ("Frontend", _range(15000, 20300), _range(18480, 23520)),
            ("Fullstack", _range(17000, 22000), _range(21000, 26250)),
            ("Mobile", _range(15000, 20000), _range(19000, 25000)),
            ("Embedded", _range(13000, 19000), _range(16800, 23520)),
        ),
    )
    return _page(
        IT,
        "Zarobki programisty w Polsce – widełki z ofert pracy",
        "Sprawdź miesięczne widełki z ofert dla programistów backend, frontend, fullstack, mobile i embedded. Osobne wyniki dla etatu i B2B.",
        f"""
        <p class="lead">W ogłoszeniach No Fluff Jobs z 2025 r. dla kategorii Backend
        mediana dolnej i górnej granicy widełek wyniosła 15&nbsp;100–22&nbsp;000 zł brutto
        miesięcznie na etacie i 20&nbsp;160–25&nbsp;200 zł miesięcznie na fakturze B2B bez VAT.</p>
        {table}
        <h2>Jak czytać te widełki</h2>
        <p>Dolna liczba to mediana dolnych stawek ze zbioru ogłoszeń, a górna to mediana
        górnych stawek z tego samego zbioru. Każdy wiersz łączy poziomy doświadczenia.
        Dane opisują ogłoszenia na jednym portalu, zebrane od stycznia do grudnia 2025 r.</p>
        <p>Kwota B2B oznacza przychód na fakturze przed własnymi podatkami i składkami.
        Kwota dla umowy o pracę jest wynagrodzeniem brutto. Porównując dwie oferty,
        uwzględnij urlop, dostępność płatnych dni wolnych i dodatkowe koszty umowy.</p>
        {_links(("Przegląd zarobków", "/zarobki/"))}
        """,
        [
            ("No Fluff Jobs, Rynek pracy IT 2025/2026, stawki według kategorii (styczeń 2026, s. 27)",
             "https://wp-insights.s3.eu-central-1.amazonaws.com/wp-content/uploads/2026/01/15073644/Rynek-pracy-IT-w-Polsce-20252026-No-Fluff-Jobs.pdf#page=27"),
        ],
    )


def pages():
    """Return the sourced pages that belong to the compensation section."""
    return [
        _retail_compare(), _lidl(), _biedronka(), _budget_hub(), _nurse(), _doctor(),
        _military(), _police(), _judges(), _budget(), _programmer(),
    ]
