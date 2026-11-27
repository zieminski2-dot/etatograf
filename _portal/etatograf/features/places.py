"""Source-backed local labour markets, wages and commuting cards."""

from html import escape
from unicodedata import normalize

from etatograf.source_data import load

REGIONAL_SOURCE = ('GUS · rynek pracy we wrześniu 2026 r.', 'https://ssgk.stat.gov.pl/Rynek_pracy.html')
COUNTY_SOURCE = ('GUS · tablice bezrobocia według powiatów, wrzesień 2026 r.', 'https://publikacje.new.stat.gov.pl/portal-publikacje/bezrobotni-zarejestrowani-i-stopa-bezrobocia-stan-w-koncu-wrzesnia-2026-r')
POZNAN_SOURCE = ('PUP w Poznaniu · rynek pracy według gmin we wrześniu 2026 r.', 'https://psz.praca.gov.pl/documents/3215613/59119973/Rynek%2Bpracy%2Bwg%2Bgmin%2Bwe%2Bwrze%C5%9Bniu%2B2026.pdf/f5e57ec4-0ea4-af64-9bcb-9f7b14be0aa8?t=1791808296536')
PIASECZNO_SOURCE = ('PUP w Piasecznie · statystyki bezrobocia', 'https://piaseczno.praca.gov.pl/rynek-pracy/statystyki-i-analizy/statystyki-bezrobocia')
WAGES_SOURCE = ('GUS · rozkład wynagrodzeń za maj 2026 r., publikacja z 4 listopada 2026 r.', 'https://stat.gov.pl/obszary-tematyczne/rynek-pracy/pracujacy-zatrudnieni-wynagrodzenia-koszty-pracy/rozklad-wynagrodzen-w-gospodarce-narodowej-w-maju-2026-r-,32,29.html')
COMMUTE_SOURCE = ('Urząd Statystyczny w Warszawie · dojazdy w NSP 2021, tablica 5 i analiza przyjazdów do Warszawy', 'https://warszawa.stat.gov.pl/files/gfx/warszawa/pl/defaultaktualnosci/744/10/2/1/dojazdy_do_pracy_w_wojewodztwie_mazowieckim_w_swietle_wynikow_nsp_2021_kontrast.pdf')
SKM_SOURCE = ('SKM Warszawa · stacje na trasach S4 i S40', 'https://www.skm.warszawa.pl/linia-s4-s40/')
JOB_BOARD = ('ePraca · oferty publicznych służb zatrudnienia', 'https://oferty.praca.gov.pl/')
REGIONS = {
    'dolnośląskie': (5.5, 0.3), 'kujawsko-pomorskie': (7.7, 0.0), 'lubelskie': (8.0, 0.1),
    'lubuskie': (6.0, 0.6), 'łódzkie': (6.4, 0.2), 'małopolskie': (5.0, 0.4),
    'mazowieckie': (4.5, 0.1), 'opolskie': (6.3, 0.1), 'podkarpackie': (9.1, 0.1),
    'podlaskie': (7.5, 0.1), 'pomorskie': (5.3, 0.2), 'śląskie': (4.8, 0.5),
    'świętokrzyskie': (8.5, 0.3), 'warmińsko-mazurskie': (9.3, 0.5),
    'wielkopolskie': (3.8, 0.4), 'zachodniopomorskie': (7.7, 0.3),
}
CAPITAL_TERYT = {
    'dolnośląskie': '0264011', 'kujawsko-pomorskie': '0461011', 'lubelskie': '0663011', 'lubuskie': '0862011',
    'łódzkie': '1061011', 'małopolskie': '1261011', 'mazowieckie': '1465011', 'opolskie': '1661011',
    'podkarpackie': '1863011', 'podlaskie': '2061011', 'pomorskie': '2261011', 'śląskie': '2469011',
    'świętokrzyskie': '2661011', 'warmińsko-mazurskie': '2862011', 'wielkopolskie': '3064011',
    'zachodniopomorskie': '3262011',
}
COUNTIES = {
    'poznan': ('Poznań', 'wielkopolskie', '3064', 1.6, 5502, 'wrzesień 2026', (POZNAN_SOURCE, COUNTY_SOURCE)),
    'powiat-poznanski': ('Powiat poznański', 'wielkopolskie', '3021', 1.4, 3162, 'wrzesień 2026', (POZNAN_SOURCE, COUNTY_SOURCE)),
    'powiat-piaseczynski': ('Powiat piaseczyński', 'mazowieckie', '1418', 4.0, 3251, 'lipiec 2026', (PIASECZNO_SOURCE,)),
}
CITIES = {'lodz': ('Łódź', '1061011'), 'poznan': ('Poznań', '3064011'), 'warszawa': ('Warszawa', '1465011'),
          'piaseczno': ('Piaseczno', '1418043')}
WAGE_COLUMNS = (('Średnia · miejsce zamieszkania', 'residence_mean'), ('Mediana · miejsce zamieszkania', 'residence_median'),
                ('Średnia · siedziba pracodawcy', 'employer_mean'), ('Mediana · siedziba pracodawcy', 'employer_median'))


def _slug(value):
    return normalize('NFKD', value.lower().replace('ł', 'l')).encode('ascii', 'ignore').decode().replace(' ', '-')


def _decimal(value, digits=1):
    return (f'{float(value):,.{digits}f}'.replace(',', '\u00a0').replace('.', ',') if value is not None else '—')


def _integer(value):
    return f'{value:,}'.replace(',', '\u00a0')


def _link(path, label):
    return f'<a href="{escape(path)}">{escape(label)}</a>'


def _links(items):
    return '<ul class="link-list">' + ''.join(f'<li>{_link(path, name)}</li>' for path, name in items) + '</ul>'


def _facts(items):
    return '<dl class="facts">' + ''.join(f'<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>' for k, v in items) + '</dl>'


def _table(caption, columns, rows):
    return ('<div class="table-scroll"><table class="data-table"><caption>' + escape(caption)
            + '</caption><thead><tr>' + ''.join(f'<th scope="col">{escape(col)}</th>' for col in columns)
            + '</tr></thead><tbody>' + ''.join(f'<tr><th scope="row">{escape(first)}</th>'
                                               + ''.join(f'<td>{escape(value)}</td>' for value in cells) + '</tr>'
                                               for first, *cells in rows) + '</tbody></table></div>')


def _page(path, title, desc, body, sources=(), section='okolica'):
    return dict(path=path, title=title, description=desc, body=body, sources=list(sources), section=section)


def _wage_inventory():
    data = load('portal-wages-gus')
    return {key: {str(row[0]): dict(zip(data['columns'], row)) for row in data[key]}
            for key in ('municipalities', 'counties')}


def _wage_facts(record, heading='Wynagrodzenia brutto · maj 2026'):
    return (f'<h2>{escape(heading)}</h2>'
            + _facts([(label, _decimal(record.get(key), 2) + ' zł' if record.get(key) is not None else 'Brak publikowanej wartości')
                      for label, key in WAGE_COLUMNS])
            + '<p class="note">Wynagrodzenia według miejsca zamieszkania opisują mieszkańców. '
            'Przekrój według siedziby pracodawcy przypisuje płace do jednostki, w której siedzibę ma podmiot. '
            'Mediana wyznacza środek rozkładu wynagrodzeń.</p>')


def _region_pages(wages):
    official = load('official')
    for region, (rate, delta) in REGIONS.items():
        slug = _slug(region)
        body = ('<p class="lead">Dane GUS na koniec września 2026 r.</p>'
                + _facts([('Stopa bezrobocia rejestrowanego', _decimal(rate) + '%'),
                          ('Zmiana względem września 2025 r.', _decimal(delta) + ' p.p.'),
                          ('Stopa bezrobocia rejestrowanego w Polsce', '5,8%')]))
        locality = wages['municipalities'][CAPITAL_TERYT[region]]
        body += _wage_facts(locality, f'{locality["name"]} · wynagrodzenia brutto w maju 2026 r.')
        sources = [REGIONAL_SOURCE, WAGES_SOURCE]
        if region == 'małopolskie':
            latest = {row['kind']: row for row in official if row['area'] == 'Małopolskie' and row['period'] == '2026-09'}
            body += ('<h2>Zwolnienia grupowe · wrzesień 2026</h2>'
                     + _facts([('Osoby w zgłoszeniach', _integer(latest['plan']['people'])),
                               ('Osoby zwolnione', _integer(latest['done']['people']))])
                     + _links([('/raporty-urzedow/wup-krakow/', 'Miesięczne dane WUP w Krakowie')]))
            sources.append(('WUP w Krakowie · zgłoszenia i wykonanie', latest['plan']['source']))
        if region == 'mazowieckie':
            body += _links([('/raporty-urzedow/warszawa/', 'Raporty urzędu miasta Warszawy')])
        body += _links([(f'/rynek-pracy/powiat/{key}/', item[0]) for key, item in COUNTIES.items() if item[1] == region]
                       + [('/rynek-pracy/wojewodztwo/', 'Wszystkie województwa'), ('/zwolnienia/', 'Rejestr zwolnień')])
        yield _page(f'/rynek-pracy/wojewodztwo/{slug}/', f'Rynek pracy · województwo {region}',
                    f'Bezrobocie rejestrowane w województwie {region} na koniec września 2026 r.', body, sources)


def _county_pages(wages):
    for slug, (name, region, code, rate, number, month, sources) in COUNTIES.items():
        body = (f'<p class="lead">Bezrobocie rejestrowane · {month}. Dane dotyczą jednostki {escape(name)}.</p>'
                + _facts([('Stopa bezrobocia', _decimal(rate) + '%'), ('Zarejestrowani bezrobotni', _integer(number))]))
        record = wages['counties'].get(code) or (wages['municipalities'].get('3064011') if slug == 'poznan' else None)
        if record:
            body += _wage_facts(record)
            sources = (*sources, WAGES_SOURCE)
        links = [(f'/praca/{slug}/', f'Gdzie szukać pracy · {name}'),
                 (f'/rynek-pracy/wojewodztwo/{_slug(region)}/', f'Województwo {region}'),
                 ('/porownaj/rynki-pracy/', 'Porównanie rynków pracy')]
        if slug == 'powiat-piaseczynski':
            links.append(('/rynek-pracy/gmina/piaseczno/dojazdy/', 'Dojazdy z Piaseczna'))
        yield _page(f'/rynek-pracy/powiat/{slug}/', f'Rynek pracy · {name}',
                    f'Bezrobocie i wynagrodzenia na lokalnym rynku pracy. {name}.', body + _links(links), sources)
        if slug != 'powiat-piaseczynski':
            yield _page(f'/praca/{slug}/', f'Gdzie szukać pracy · {name}',
                        f'Dane o bezrobociu i publiczne oferty pracy. {name}.',
                        f'<p class="lead">Stopa bezrobocia rejestrowanego wynosiła {_decimal(rate)}% ({month}). '
                        'W ePracy wybierz powiat i zawód, aby sprawdzić aktywne ogłoszenia.</p>'
                        + _links([(JOB_BOARD[1], 'Otwórz wyszukiwarkę ofert ePraca'),
                                  (f'/rynek-pracy/powiat/{slug}/', 'Statystyki lokalnego rynku pracy')]), (*sources, JOB_BOARD))


def _municipal_pages(wages):
    for slug, (name, code) in CITIES.items():
        record = wages['municipalities'].get(code)
        links = [('/rynek-pracy/gmina/', 'Gminy w zestawieniu')]
        if record:
            links.append((f'/zarobki/gmina/{slug}/', f'Wynagrodzenia w gminie · {name}'))
            yield _page(f'/zarobki/gmina/{slug}/', f'Zarobki · {name}',
                        f'Średnia i mediana wynagrodzeń w gminie {name} według GUS w kolejnych miesiącach.',
                        f'<p class="lead">Dane GUS dla jednostki TERYT {escape(code)}.</p>'
                        + _wage_facts(record) + _links([(f'/rynek-pracy/gmina/{slug}/', 'Rynek pracy w gminie')]),
                        [WAGES_SOURCE], 'zarobki')
        if slug == 'piaseczno':
            links.append(('/rynek-pracy/gmina/piaseczno/dojazdy/', 'Dojazdy do pracy z Piaseczna'))
        yield _page(f'/rynek-pracy/gmina/{slug}/', f'Rynek pracy · gmina {name}',
                    f'Dane o pracy i wynagrodzeniach dla gminy {name}.',
                    (f'<p class="lead">Gmina {escape(name)} · jednostka TERYT {escape(code)}.</p>'
                     + (_wage_facts(record) if record else '') + _links(links)), [WAGES_SOURCE] if record else [])


def _commute():
    return _page('/rynek-pracy/gmina/piaseczno/dojazdy/', 'Dojazdy do pracy z Piaseczna',
                 'Dojazdy z części miejskiej i wiejskiej Piaseczna do innych jednostek i do Warszawy według NSP 2021.',
                 '<p class="lead">Narodowy Spis Powszechny 2021 pokazuje kierunki dojazdów pracowników najemnych '
                 'według miejsca zamieszkania i pracy.</p>'
                 + _table('Pracownicy najemni wyjeżdżający do pracy · NSP 2021',
                          ('Część gminy', 'Do innych jednostek', 'Do Warszawy, w zaokrągleniu'),
                          [('Miasto Piaseczno', '12\u00a0510', '8,6 tys.'), ('Obszar wiejski', '11\u00a0420', '6,9 tys.')])
                 + '<h2>Dojazd koleją</h2><p>Stacja Piaseczno jest na trasach SKM S4 i S40. '
                 'Sprawdź przystanki, aktualny rozkład i przesiadki przed podróżą.</p>'
                 + _links([(SKM_SOURCE[1], 'Trasy i przystanki SKM S4 i S40'),
                           ('/rynek-pracy/powiat/powiat-piaseczynski/', 'Rynek pracy w powiecie piaseczyńskim')]),
                 (COMMUTE_SOURCE, SKM_SOURCE))


def _compare_form():
    rows = ''.join(f'<tr data-measure="{escape(key)}"><th scope="row">{escape(label)}</th><td></td><td></td></tr>'
                   for label, key in WAGE_COLUMNS)
    return ('<section data-county-comparison aria-labelledby="county-title">'
            '<h2 id="county-title">Porównaj płace w powiatach</h2><p>Wybierz dwie z 380 jednostek. Wszystkie stawki są '
            'miesięcznymi wynagrodzeniami brutto według GUS w wybranym miesiącu.</p>'
            '<form hidden><fieldset><legend>Powiaty</legend>'
            '<label>Pierwszy powiat <select name="left" data-default="1418"></select></label> '
            '<label>Drugi powiat <select name="right" data-default="1465"></select></label> <label>Miesiąc <select name="period"></select></label></fieldset></form>'
            '<p role="status"></p><div data-county-output class="table-scroll" hidden>'
            '<table class="data-table"><caption>Wynagrodzenia według miejsca zamieszkania i siedziby pracodawcy</caption>'
            '<thead><tr><th scope="col">Miara</th><th scope="col" data-county-heading>Pierwszy powiat</th>'
            '<th scope="col" data-county-heading>Drugi powiat</th></tr></thead><tbody>'
            + rows + '</tbody></table><p><a data-county-source>Publikacja GUS za wybrany miesiąc</a></p></div>'
            '<p class="note">Mediana to wartość środkowa rozkładu. Średnia uwzględnia także skrajne wynagrodzenia. '
            'Miejsce zamieszkania przypisuje płacę do powiatu mieszkańca, a siedziba pracodawcy do powiatu podmiotu.</p>'
            '<p><a href="/eksport/place-gminy.json" download>Pobierz dane GUS dla powiatów i gmin (JSON)</a></p>'
            '</section><script defer src="/wage-history.js?v=1"></script><script defer src="/compare-places.js?v=2"></script>')


def _comparison(wages):
    city = wages['municipalities']['3064011']
    county = wages['counties']['3021']
    rows = [('Stopa bezrobocia · wrzesień 2026', '1,6%', '1,4%'),
            ('Zarejestrowani bezrobotni · wrzesień 2026', '5\u00a0502', '3\u00a0162')]
    rows += [(label + ' · maj 2026', _decimal(city[key], 2) + ' zł', _decimal(county[key], 2) + ' zł')
             for label, key in WAGE_COLUMNS]
    return _page('/porownaj/rynki-pracy/', 'Porównanie rynków pracy w powiatach',
                 'Porównaj cztery miary wynagrodzeń GUS w powiatach i sprawdź dane o bezrobociu dla Poznania oraz powiatu poznańskiego.',
                 _compare_form() + '<h2>Poznań i powiat poznański</h2><p>Poznań jest miastem na prawach powiatu. Powiat poznański obejmuje odrębne gminy wokół miasta.</p>'
                 + _table('Wspólne okresy i definicje wskaźników', ('Wskaźnik', 'Poznań', 'Powiat poznański'), rows)
                 + _links([('/rynek-pracy/powiat/poznan/', 'Rynek pracy w Poznaniu'),
                           ('/rynek-pracy/powiat/powiat-poznanski/', 'Rynek pracy w powiecie poznańskim')]),
                 (POZNAN_SOURCE, COUNTY_SOURCE, WAGES_SOURCE))


def pages():
    wages = _wage_inventory()
    region_prefix = '/rynek-pracy/wojewodztwo/'
    county_prefix = '/rynek-pracy/powiat/'
    city_prefix = '/rynek-pracy/gmina/'
    overview = '<p class="lead">Wybierz obszar, żeby sprawdzić dane dla właściwej jednostki terytorialnej.</p>'
    return [
        _page(region_prefix, 'Rynki pracy według województw', 'Stopa bezrobocia rejestrowanego w 16 województwach.',
              overview + _links([(region_prefix + _slug(r) + '/', r.capitalize()) for r in REGIONS]), [REGIONAL_SOURCE]),
        _page(county_prefix, 'Rynki pracy według powiatów', 'Dane o bezrobociu i wynagrodzeniach w wybranych powiatach.',
              overview + _links([(county_prefix + slug + '/', item[0]) for slug, item in COUNTIES.items()])),
        _page(city_prefix, 'Praca i wynagrodzenia w gminach', 'Dane o wynagrodzeniach i dojazdach dla wybranych gmin.',
              overview + _links([(city_prefix + slug + '/', item[0]) for slug, item in CITIES.items()])),
        *_region_pages(wages), *_county_pages(wages), *_municipal_pages(wages), _commute(), _comparison(wages),
    ]
