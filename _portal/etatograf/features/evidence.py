"""Source-backed pages for official reports, Eurostat and company ownership."""

from collections import defaultdict
from html import escape

from etatograf.source_data import load

KRAKOW = '/raporty-urzedow/wup-krakow/'
WARSAW = '/raporty-urzedow/warszawa/'
EUROPE = '/europa/polska-niemcy/'
EUROSTAT = 'https://ec.europa.eu/eurostat/databrowser/view/une_rt_m/default/table'
EUROSTAT_RELEASE = 'https://ec.europa.eu/eurostat/en/web/products-euro-indicators/w/3-30102026-bp'
GROUP_DISMISSALS_ACT = 'https://eli.gov.pl/eli/DU/2026/1195/ogl'
PRG = 'https://www.geoportal.gov.pl/pl/dane/panstwowy-rejestr-granic-prg/'
MONTHS = ('styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec', 'lipiec',
          'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień')
PROFIT_NOTE = 'Miejsce wykorzystania zysku ustalamy na podstawie dokumentów o jego podziale i późniejszych przepływach.'


def _page(path, title, description, body, sources=(), section='dane'):
    return dict(path=path, title=title, description=description, section=section,
                body=body, sources=list(sources))


def _link(label, url):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def _links(links):
    return '<ul class="link-list">' + ''.join(f'<li>{_link(*item)}</li>' for item in links) + '</ul>'


def _table(caption, headers, rows):
    """Build a table from HTML cells escaped by the caller."""
    head = ''.join(f'<th scope="col">{escape(header)}</th>' for header in headers)
    body = ''.join(f'<tr><th scope="row">{label}</th>' + ''.join(f'<td>{cell}</td>' for cell in cells)
                   + '</tr>' for label, *cells in rows)
    return (f'<div class="table-scroll"><table class="data-table"><caption>{escape(caption)}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def _number(value):
    return f'{value:,}'.replace(',', '\u00a0') if value is not None else '—'


def _decimal(value):
    return f'{value:.1f}'.replace('.', ',')


def _month(period):
    year, month = period.split('-')
    return f'{MONTHS[int(month) - 1]} {year}'


def _time(period):
    return f'<time datetime="{escape(period)}">{escape(_month(period))}</time>'


def _facts(items):
    return ('<dl class="facts">' + ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>'
                                          for label, value in items) + '</dl>')


def _malopolska_years(periods):
    source_root = 'https://wupkrakow.praca.gov.pl/documents/d/wojewodzki-urzad-pracy-w-krakowie/'
    report_2022 = source_root + 'raport-ocena-sytuacji-na-rynku-pracy-wojewodztwa-malopolskiego-w-2022-roku'
    report_2024 = source_root + 'ocena-sytuacji-na-rynku-pracy-2024-raport'
    annual = {year: (people, None, _link('Raport WUP 2022 · wykres 19', report_2022))
              for year, people in [(2019, 7840), (2020, 5988), (2021, 2659), (2022, 4139)]}
    annual[2023] = (1310, None, _link('Raport WUP 2024 · s. 29', report_2024))
    for year in sorted({int(period[:4]) for period in periods}):
        records = [periods.get(f'{year}-{month:02}') for month in range(1, 13)]
        if all(row and all(row.get(kind, {}).get('people') is not None for kind in ('plan', 'done'))
               for row in records):
            planned, done = (sum(row[kind]['people'] for row in records) for kind in ('plan', 'done'))
            annual[year] = (planned, done, _link('Tabela miesięczna WUP', records[-1]['plan']['source']))
    rows = [(str(year), _number(people), _number(done), source)
            for year, (people, done, source) in sorted(annual.items(), reverse=True)]
    return ('<h2 id="roczne">Zwolnienia grupowe w Małopolsce od 2019 roku</h2>'
            '<p>Tabela obejmuje pełne lata. Zgłoszenia pokazują, ile osób pracodawcy zamierzali zwolnić. '
            'Wykonanie pokazuje, ile osób zostało zwolnionych w danym roku. W starszych raportach wykorzystaliśmy serię zgłoszeń.</p>'
            + _table('Pełne lata · liczba osób', ('Rok', 'Osoby w zgłoszeniach', 'Osoby zwolnione', 'Źródło'), rows))


def _report(path, title, area, official, index):
    periods = defaultdict(dict)
    for record in official:
        if record['area'] == area:
            periods[record['period']][record['kind']] = record

    latest = max(periods)
    years = defaultdict(list)
    for period in sorted(periods, reverse=True):
        years[period[:4]].append(period)

    date_range = f'{_month(min(periods)).capitalize()} – {_month(latest)}'
    description = f'Miesięczne zgłoszenia i wykonanie zwolnień grupowych. {date_range}.'
    body = (f'<p class="lead">{escape(date_range)}. '
            'Zestawienie osób i zakładów według miesiąca zgłoszenia albo wykonania.</p>'
            f'<h2>Ostatni miesiąc w zestawieniu</h2><p>{_time(latest)}</p>'
            + _facts([
                ('Osoby w zgłoszeniach', _number(periods[latest].get('plan', {}).get('people'))),
                ('Osoby zwolnione', _number(periods[latest].get('done', {}).get('people'))),
            ]))
    if area == 'Małopolskie':
        description = f'Roczne zgłoszenia zwolnień grupowych od 2019 r. i dane miesięczne za okres {date_range.lower()}.'
        body += _malopolska_years(periods)
    if len(years) > 1:
        body += _links([(year, f'#rok-{year}') for year in years])

    for year, year_periods in years.items():
        rows = []
        for period in year_periods:
            plan = periods[period].get('plan', {})
            done = periods[period].get('done', {})
            sources = dict.fromkeys(record['source'] for record in periods[period].values())
            unique_source = len(sources) == 1
            document = 'Tabela WUP' if area == 'Małopolskie' else 'PDF urzędu'
            if unique_source:
                source_cell = _link(f'{document} · {_month(period)}', next(iter(sources)))
            else:
                source_cell = ' · '.join(_link(label, record['source']) for label, record in
                                         [('Zgłoszenia', plan), ('Wykonanie', done)] if record)
            rows.append((_time(period), _number(plan.get('people')), _number(plan.get('firms')),
                         _number(done.get('people')), _number(done.get('firms')), source_cell))
        body += f'<h2 id="rok-{year}">{year}</h2>' + _table(
            f'Zwolnienia grupowe · {area} · {year}',
            ('Miesiąc', 'Osoby w zgłoszeniach', 'Zakłady zgłaszające', 'Osoby zwolnione',
             'Zakłady zwalniające', 'Dokument źródłowy'), rows)

    territory = ('Zgłoszenia rejestrują powiatowe urzędy pracy w Małopolsce.' if area == 'Małopolskie'
                 else 'Dane obejmują zawiadomienia obsługiwane przez Urząd Pracy m.st. Warszawy.')
    body += (f'<h2>Jak czytać raport</h2><p>{territory} Zawiadomienie może obejmować pracowników z innych '
             'miejscowości. Realizacja jednego zgłoszenia może trwać kilka miesięcy. Ten sam zakład może pojawić się '
             'w więcej niż jednym miesiącu, więc sumowanie miesięcznych liczb zakładów prowadzi do powtórzeń.</p>'
             '<p class="note">Znak „—” oznacza brak liczby w zestawieniu. Zero oznacza wartość podaną przez urząd.</p>'
             + _links([('Wszystkie raporty urzędów', '/raporty-urzedow/'), ('Metodologia', '/metodologia/')]))
    return _page(path, title, description, body, [(index['name'] + ' · publikacje', index['url'])])


def _report_index():
    return _page('/raporty-urzedow/', 'Raporty urzędów pracy',
                 'Miesięczne zgłoszenia i wykonanie zwolnień grupowych w Małopolsce i Warszawie.',
                 '<p class="lead">Wybierz urząd, żeby sprawdzić planowane i dokonane zwolnienia grupowe '
                 'oraz otworzyć raport za dany miesiąc.</p>'
                 + _links([('WUP w Krakowie · Małopolska', KRAKOW),
                           ('Urząd Pracy m.st. Warszawy · Warszawa', WARSAW)])
                 + '<p class="note">Obszar przypisujemy według urzędu publikującego dane. '
                 'Warszawa jest obszarem urzędu miejskiego, a dane WUP w Krakowie obejmują województwo małopolskie.</p>')


def _period_filters(periods):
    options = ''.join(f'<option value="{escape(period)}">{escape(_month(period))}</option>' for period in periods)
    return ('<form data-evidence-period-filter hidden><fieldset><legend>Filtruj okres</legend>'
            '<label>Od <select name="from"><option value="">Od początku zestawienia</option>'
            + options + '</select></label> <label>Do <select name="to"><option value="">Do ostatniego odczytu</option>'
            + options + '</select></label> <button type="reset">Wyczyść filtr</button></fieldset>'
            '<p role="status" data-period-status></p></form>')


def _europe(data):
    poland, germany, union = (data[code] for code in ('PL', 'DE', 'EU27_2020'))
    shared = sorted(set(poland) & set(germany) & set(union), reverse=True)
    latest = shared[0]
    rows = [(_time(period), *(_decimal(series[period]) + '%' for series in (poland, germany, union)),
             _decimal(germany[period] - poland[period]) + ' p.p.') for period in shared]
    return _page(EUROPE, 'Bezrobocie w Polsce i Niemczech',
                 'Miesięczna stopa bezrobocia w Polsce, Niemczech i UE według wspólnej metodologii Eurostatu.',
                 '<p class="lead">Porównanie tego samego miesiąca w Polsce, Niemczech i całej Unii Europejskiej.</p>'
                 f'<p>Najnowszy miesiąc w zestawieniu to {_time(latest)}. Różnica między Niemcami a Polską wyniosła '
                 f'{_decimal(germany[latest] - poland[latest])} p.p.</p>'
                 + _facts([('Polska', _decimal(poland[latest]) + '%'), ('Niemcy', _decimal(germany[latest]) + '%'),
                           ('UE-27', _decimal(union[latest]) + '%')])
                 + '<section data-evidence-periods aria-label="Miesięczne porównanie bezrobocia">'
                 + _period_filters(shared)
                 + _table('Harmonizowana miesięczna stopa bezrobocia',
                          ('Miesiąc', 'Polska', 'Niemcy', 'UE-27', 'Niemcy minus Polska'), rows)
                 + '</section><script defer src="/evidence-tools.js"></script>'
                 + '<h2>Jak powstało porównanie</h2><p>Eurostat podaje udział osób bezrobotnych wśród aktywnych '
                 'zawodowo w wieku 15–74 lat. Dane obejmują obie płcie i są wyrównane sezonowo. '
                 'Komunikat Eurostatu z 30 października 2026 r. dokumentuje odczyt za wrzesień 2026 r. '
                 'Eurostat może później zrewidować wartości w bazie danych.</p>'
                 '<p class="note">Parametry serii <code>une_rt_m</code> to miesięczne dane wyrównane sezonowo '
                 '(<code>SA</code>), procent aktywnych zawodowo (<code>PC_ACT</code>), ogółem (<code>T</code>) '
                 'i wiek 15–74 lata (<code>Y15-74</code>).</p>'
                 + _links([('Rejestr zwolnień i zmian warunków pracy w Polsce', '/zwolnienia/'),
                           ('Rejestr zapowiedzi nowych miejsc pracy w Polsce', '/nowe-miejsca-pracy/'),
                           ('Metodologia portalu', '/metodologia/')]),
                 [('Eurostat · komunikat z 30 października 2026 r.', EUROSTAT_RELEASE),
                  ('Eurostat · baza danych une_rt_m', EUROSTAT)])


def _method(sources):
    return _page('/metodologia/', 'Metodologia Etatografu',
                 'Jak Etatograf czyta zapowiedzi pracodawców, raporty urzędów, Eurostat i dokumenty właścicielskie.',
                 '<p class="lead">Każdy rodzaj danych opisuje inny etap lub wymiar zmian na rynku pracy.</p>'
                 '<h2>Zapowiedzi pracodawców</h2><p>Atlas wybiera publicznie udokumentowane zapowiedzi zmian '
                 'zatrudnienia. Wpis łączy pracodawcę, datę ogłoszenia, kierunek zmiany i link do źródła. '
                 'Gdy źródło podaje przedział liczbowy, do sumy trafia dolna granica. Wartość „do” pozostaje '
                 'limitową wielkością planu. Punkty na mapie oznaczają miejscowości z publikacji. Plany obejmujące '
                 'wiele zakładów bez znanego podziału regionalnego wchodzą do sumy dla Polski. '
                 'Brak punktu oznacza, że rejestr nie zawiera obserwacji dla tej miejscowości w wybranym zakresie.</p>'
                 '<h2>Zgłoszenia i wykonanie</h2><p>W tabelach urzędów przypisujemy nowe zawiadomienia do miesiąca '
                 'zgłoszenia, a zwolnienia zrealizowane do miesiąca wykonania. Zgłoszenie może obejmować kilka '
                 'miesięcy realizacji. Odejmowanie wykonania od zgłoszeń w jednym miesiącu miesza różne grupy osób. '
                 'Zasięg danych wyznacza urząd sprawozdawczy, a ten sam zakład może wystąpić w kilku miesiącach.</p>'
                 '<h2>Porównania między krajami</h2><p>Stosujemy harmonizowaną stopę bezrobocia Eurostatu z badania '
                 'siły roboczej. Dane wyrównane sezonowo odnoszą się do aktywnych zawodowo w wieku 15–74 lat. '
                 'Porównanie wymaga tej samej definicji, jednostki i tego samego miesiąca dla obu krajów.</p>'
                 '<h2>Kontrola właścicielska i zysk</h2><p>Udziały w kapitale lub głosach przypisujemy do konkretnej '
                 'spółki i daty dokumentu. Uchwała o podziale wyniku pozwala stwierdzić, jaka część zysku została '
                 'przeznaczona na dywidendę albo na kapitał spółki. Miejsce wydania środków wymaga osobnych danych '
                 'o inwestycjach, wypłatach lub innych przepływach w danym kraju.</p>'
                 + _links([('Wykaz źródeł', '/zrodla/'), ('Raporty urzędów', '/raporty-urzedow/'),
                           ('Polska i Niemcy w Eurostacie', EUROPE), ('Kapitał i własność', '/kapital/')]),
                 [('Ustawa o zwolnieniach grupowych · Dz.U. 2026 poz. 1195', GROUP_DISMISSALS_ACT),
                  ('Geoportal · Państwowy Rejestr Granic', PRG), ('Eurostat · une_rt_m', EUROSTAT),
                  ('Eurofound · zapowiedzi restrukturyzacji w Polsce', sources['erm']['url'])])


def _sources(sources):
    rows = [(_link(item['name'], item['url']), escape(item['scope']),
             'Komunikaty i indeksy publikacji' if item['adapter'] in {'office', 'documents', 'municipal'}
             else 'Dane i dokumenty źródłowe') for item in sources.values()]
    return _page('/zrodla/', 'Źródła danych Etatografu',
                 'Wykaz źródeł danych o rynku pracy oraz odnośniki do raportów i dokumentów właścicielskich.',
                 '<p class="lead">Publikacje urzędowe, dane Eurostatu i dokumenty, na których opiera się atlas.</p>'
                 + _links([('Metodologia', '/metodologia/'), ('Raporty urzędów pracy', '/raporty-urzedow/'),
                           ('Porównanie Polski i Niemiec', EUROPE), ('Dokumenty właścicielskie spółek', '/kapital/')])
                 + _table('Źródła monitorowane przez atlas', ('Instytucja', 'Zakres', 'Typ publikacji'), rows)
                 + '<p class="note">Indeksy urzędowe ułatwiają odnajdywanie nowych publikacji. '
                 'Dostępne miesięczne szeregi zgłoszeń i wykonania znajdziesz w raportach urzędów.</p>')


def _company_path(slug):
    return f'/firmy/{slug}/wlasciciel/'


def _companies(capital):
    dino, orange = (capital[name] for name in ('Dino Polska', 'Orange Polska'))
    return [
        dict(slug='biedronka', name='Biedronka', operator='Jeronimo Martins Polska S.A.', place='Kostrzyn',
             region='Wielkopolskie', control='Portugalia · Grupa Jerónimo Martins',
             date='31 grudnia 2025 r. · dane grupy',
             ownership='Polską sieć Biedronka prowadzi Jeronimo Martins Polska S.A. (KRS 0000222483). '
                       'W nocie 25 skonsolidowanego sprawozdania za 2025 r. portugalska Grupa Jerónimo Martins '
                       'wykazuje 100% udziału w polskiej spółce. Wpis udostępniony na podstawie KRS wskazuje '
                       'Warta – Retail & Services Investments B.V. jako jedynego bezpośredniego akcjonariusza. '
                       'Sprawozdanie jednostkowe Jerónimo Martins potwierdza pełny udział w tej spółce z Amsterdamu.',
             document=('Raport Jerónimo Martins za 2025 r. · nota 25 o spółkach zależnych',
                       'https://reports.jeronimomartins.com/annual-report/2025/financial-statements/'
                       'consolidated-financial-statements/notes-to-the-consolidated-financial-statements/'
                       '25-group-subsidiaries.html'),
             extra=[('Biedronka · dane operatora i siedziby', 'https://www.biedronka.pl/pl/investors'),
                    ('Rejestr.io · jedyny akcjonariusz według KRS 0000222483',
                     'https://rejestr.io/krs/222483/jeronimo-martins-polska'),
                    ('Sprawozdanie jednostkowe Jerónimo Martins · nota 25 o spółce Warta',
                     'https://www.reports.jeronimomartins.com/annual-report/2025/financial-statements/'
                     'individual-financial-statements/notes-to-the-individual-financial-statements/25-subsidiaries.html')]),
        dict(slug='lidl', name='Lidl', operator='Lidl sp. z o.o. sp.k.', place='Jankowice',
             region='Wielkopolskie', control='Niemcy · Lidl Stiftung & Co. KG',
             date='Rok obrotowy 2025 (do 28 lutego 2026 r.) · struktura grupy',
             ownership='Lidl Polska w raporcie za lata obrotowe 2023–2024 wskazuje Lidl Stiftung & Co. KG '
                       'z siedzibą w Neckarsulm jako podmiot, od którego jest pośrednio zależny. '
                       'Raport spółek Grupy Schwarz za kolejny rok obrotowy pokazuje Lidl sp. z o.o. sp.k. '
                       'wśród krajowych spółek grupy Lidl.',
             document=('Grupa Schwarz · raport GJ 2025, schemat spółek na s. 8',
                       'https://gruppe.schwarz/asset/download/59222/file/'
                       'Nachhaltigkeitsbericht_GJ2025_Unternehmen-der-Schwarz-Gruppe.pdf#page=8'),
             extra=[('Lidl Polska · raport zrównoważonego rozwoju za lata obrotowe 2023–2024',
                     'https://firma.lidl.pl/asset/download/19733/file/'
                     'Lidl%20Polska_Raport%20%20CSR_FY23-24.pdf?version=3')]),
        dict(slug='dino-polska', name=dino['name'], operator='Dino Polska S.A.', place=dino['place'],
             region='Wielkopolskie', control='Polska · ' + dino['owner'], date='5 listopada 2026 r.',
             ownership='Raport Dino za III kwartał 2026 r. wykazuje dla Tomasza Biernackiego wraz '
                       'z podmiotem zależnym 501 600 000 akcji oraz 51,16% kapitału i głosów na walnym zgromadzeniu.',
             document=('Dino Polska · raport za III kwartał 2026, pkt 2.2',
                       'https://grupadino.pl/wp-content/uploads/2026/11/Dino-Polska-S.A.-raport-za-III-kw.-2026.pdf'),
             extra=[('Dino Polska · akcjonariat', dino['source'])],
             profit=('22 czerwca 2026 r. walne zgromadzenie przeznaczyło cały jednostkowy zysk netto '
                     f'za {dino["year"]} r., czyli {dino["profit"]}, na kapitał zapasowy spółki.'),
             profit_document=('Dino Polska · uchwała 7/6/2026 o podziale zysku', dino['report'])),
        dict(slug='orange-polska', name=orange['name'], operator='Orange Polska S.A.', place=orange['place'],
             region='Mazowieckie', control='Francja · Orange S.A.', date='10 kwietnia 2026 r.',
             ownership=orange['evidence'], document=('Orange Polska · akcjonariat na 10 kwietnia 2026 r.', orange['source']),
             extra=[('Orange Polska · siedziba i grupa', 'https://www.orange-ir.pl/pl/o-spolce/')],
             profit=('Walne zgromadzenie ustaliło dywidendę z zysków za 2025 r. na 0,61 zł na akcję, '
                     'łącznie 800 538 062,19 zł. Data wypłaty to 8 lipca 2026 r. Przy pakiecie z 10 kwietnia '
                     '2026 r. na Orange S.A. przypadałoby około 405,65 mln zł brutto. '
                     'To obliczenie zależy od liczby akcji w dniu ustalenia prawa do dywidendy, 24 czerwca 2026 r.'),
             profit_document=('Orange Polska · raport bieżący 11/2026 o dywidendzie', orange['report'])),
    ]


def _owner(company):
    sources = [company['document'], *company['extra']]
    body = (f'<p class="lead">{escape(company["ownership"])}</p>'
            + _facts([('Spółka w Polsce', company['operator']), ('Siedziba w Polsce', company['place']),
                      ('Kontrola właścicielska', company['control']), ('Data danych o kontroli', company['date'])]))
    if company.get('profit'):
        body += f'<h2>Podział zysku za 2025 r.</h2><p>{escape(company["profit"])}</p>'
        sources.append(company['profit_document'])
    body += f'<p class="note">{escape(PROFIT_NOTE)}</p>' + _links([
        ('Kapitał i własność według regionu', '/kapital/'), ('Metodologia', '/metodologia/')])
    return _page(_company_path(company['slug']), f'{company["name"]} – kto jest właścicielem?',
                 f'{company["name"]} – właściciel, polska spółka i dokumenty o kontroli.', body, sources, 'firmy')


def _plant_map(mapped, geography, places):
    regions = ''.join(f'<path d="{escape(region["d"])}"/>' for region in geography['regions'])
    markers = []
    for number, (event, record) in enumerate(mapped, start=1):
        plant = event['plant']
        x, y = record.get('xy') or places[record['place']]['xy']
        color = '#2b6445' if record['country'] == 'Polska' else '#354e73'
        if record.get('construction'):
            shape = f'<path d="M{x},{y-20} L{x+20},{y} L{x},{y+20} L{x-20},{y} Z"/>'
        else:
            shape = f'<circle cx="{x}" cy="{y}" r="17"/>'
        label = f'{number}. {event["city"]}, {record["owner"]}'
        markers.append(f'<a href="#kapital-{escape(plant)}" aria-label="{escape(label)}" tabindex="0">'
                       f'<title>{escape(label)}</title><g fill="{color}" stroke="#fffefa" stroke-width="2">{shape}</g>'
                       f'<text x="{x}" y="{y}" fill="#fffefa" text-anchor="middle" dominant-baseline="central" '
                       f'font-size="16" font-weight="700" aria-hidden="true">{number}</text></a>')
    return ('<figure><svg xmlns="http://www.w3.org/2000/svg" viewBox="100 24 510 450" width="680" '
            'role="group" aria-label="Mapa zakładów z udokumentowanym podmiotem kontrolującym">'
            '<rect x="100" y="24" width="510" height="450" fill="#e7eeeb" rx="9" aria-hidden="true"/>'
            f'<g fill="#faf8ee" stroke="#b2bbae" stroke-width="1.15" aria-hidden="true">{regions}</g>'
            + ''.join(markers) + '</svg>'
            '<figcaption>Zielone znaczniki wskazują podmiot z Polski, a granatowe podmiot zagraniczny. '
            'Romb oznacza centrum w budowie. Wybierz numer, aby przejść do opisu i źródeł. '
            'Punkty wskazują miejscowości zakładów.</figcaption></figure>')


def _plants(events_data, evidence, geography, places):
    plants = {event['plant']: event for event in events_data['events'] if event.get('plant')}
    ordered = sorted(plants.values(), key=lambda event: (event['region'], event['city']))
    mapped = [(event, evidence[event['plant']]) for event in ordered if evidence.get(event['plant'], {}).get('country')]
    unknown = len(plants) - len(mapped)

    def plant_entry(event, record):
        plant = event['plant']
        company = events_data['companies'][event['company']]['name']
        return (f'<li id="kapital-{escape(plant)}"><p><strong>{escape(company)} · {escape(event["city"])}</strong> '
                f'<span>({escape(event["region"])})</span></p>'
                + (f'<p>{escape(record["owner"])} · {escape(record["country"])}</p>' if record.get('country') else '')
                + (f'<p>{escape(record["detail"])}</p>' if record.get('detail') else '')
                + '<p>' + ' · '.join(_link(*link) for link in [
                    ('Karta zakładu', f'/zaklady/{plant}/'), ('Zdarzenie', f'/zdarzenia/{event["slug"]}/'),
                    *record.get('sources', [])]) + '</p></li>')

    return ('<h2>Zakłady w rejestrze zdarzeń</h2><p>Zakres mapy obejmuje obiekty z kartami zakładów w rejestrze. '
            'Pokazujemy podmiot kontrolujący operatora lub inwestora. W Raciborzu pokazujemy nabywcę udokumentowanej '
            'części aktywów. Punkty obejmują też zakłady w likwidacji i inwestycje w budowie.</p>'
            + _facts([('Zakłady i inwestycje z kartą', _number(len(plants))),
                      ('Z udokumentowanym krajem kontroli', _number(len(mapped))),
                      ('Bez przypisanego kraju kontroli', _number(unknown))])
            + _plant_map(mapped, geography, places)
            + '<ol>' + ''.join(plant_entry(event, record) for event, record in mapped) + '</ol>'
            + ('<h3>Bez przypisanego kraju kontroli</h3><ul>'
               + ''.join(plant_entry(event, evidence.get(event['plant'], {}))
                         for event in ordered if not evidence.get(event['plant'], {}).get('country'))
               + '</ul>' if unknown else ''))


def _capital(companies, events, evidence, geography, places):
    rows = [(_link(company['name'], _company_path(company['slug'])),
             escape(company['region'] + ' · ' + company['place']), escape(company['control']),
             escape(company['date']), _link(*company['document']))
            for company in sorted(companies, key=lambda c: (c['region'], c['place']))]
    return _page('/kapital/', 'Kapitał i własność firm w Polsce',
                 'Mapa zakładów i wykaz siedzib w Polsce z dokumentami o kontroli właścicielskiej.',
                 '<p class="lead">Wybierz zakład na mapie, aby sprawdzić kontrolujący go podmiot i powiązane zdarzenie.</p>'
                 + _plants(events, evidence, geography, places)
                 + '<h2>Siedziby spółek w Polsce</h2>'
                 + _table('Wybrane firmy według województwa siedziby',
                          ('Firma', 'Siedziba w Polsce', 'Kontrola właścicielska', 'Data danych', 'Dokument'), rows)
                 + f'<p class="note">{escape(PROFIT_NOTE)} Opis decyzji o podziale zysku znajduje się w kartach '
                 'Dino Polska i Orange Polska.</p>'
                 + _links([('Firmy i zakłady w rejestrze', '/firmy/'),
                           ('Mapa własności w atlasie', '/#kapital'),
                           ('Jak czytać dokumenty właścicielskie', '/metodologia/')]),
                 [('Geoportal · granice województw', PRG)], section='firmy')


def pages():
    official = load('official')
    sources = {item['id']: item for item in load('sources')}
    companies = _companies({item['name']: item for item in load('capital')})
    return [
        _sources(sources),
        _method(sources),
        _report_index(),
        _report(KRAKOW, 'Zwolnienia grupowe w Małopolsce · WUP w Krakowie', 'Małopolskie', official, sources['wup-kr']),
        _report(WARSAW, 'Zwolnienia grupowe · Urząd Pracy m.st. Warszawy', 'Warszawa', official, sources['pup-wa']),
        _europe(load('euro')),
        _capital(companies, load('portal-events'), load('portal-evidence'), load('geography'), load('places')),
        *(_owner(company) for company in companies),
    ]
