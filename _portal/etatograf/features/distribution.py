"""Static RSS subscriptions, weekly reports, media downloads and source submissions."""

import csv
import io
import json
import unicodedata
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from email.utils import format_datetime
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

ORIGIN = 'https://etatograf.pl'
ISSUES = 'https://github.com/zieminski2-dot/etatograf/issues/new'
CSV_PATH = '/dane/zdarzenia.csv'
JSON_PATH = '/dane/zdarzenia.json'
WEEKS = '/raporty/tydzien/'
KINDS = {'loss': 'Zwolnienia', 'gain': 'Nowe miejsca pracy', 'terms': 'Zmiany warunków pracy'}
TOPIC_PATHS = {
    'loss': ('zwolnienia', '/zwolnienia/'),
    'gain': ('nowe-miejsca-pracy', '/nowe-miejsca-pracy/'),
    'terms': ('zmiany-warunkow', '/alerty/#tematy'),
}
GUS_TERYT = Path(__file__).resolve().parents[2] / 'data' / 'portal-wages-gus.json'
# Checked event sites and their municipalities (TERYT). Gądki is in gmina Kórnik.
# Regional reports and headquarters alone do not establish an affected site.
EVENT_MUNICIPALITIES = {
    'amazon-dobromierz-2026-centrum-logistyczne': ('Dobromierz', '0219032'),
    'grupa-swit-raciborz-2026-wznowienie-produkcji': ('Racibórz', '2411011'),
    'pratt-whitney-rzeszow-2026-rozbudowa': ('Rzeszów', '1863011'),
    'rafil-radom-2026-likwidacja': ('Radom', '1463011'),
    'siemens-mobility-gadki-2026-centrum-serwisowe': ('Gądki', '3021093'),
    'telmex-biskupiec-2026-plan-likwidacji': ('Biskupiec', '2814023'),
    'tn-polska-krasnik-2026-zwolnienia-grupowe': ('Kraśnik', '0607011'),
}
CHART_COLORS = ('#944c49', '#376d55', '#6b5989', '#536f7c')
ATOM = 'http://www.w3.org/2005/Atom'
ET.register_namespace('atom', ATOM)


def _page(path, title, description, body):
    return dict(path=path, title=title, description=description, body=body, section='serwis')


def _a(label, url):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def _links(items):
    return '<ul class="link-list">' + ''.join(f'<li>{_a(label, path)}</li>' for label, path in items) + '</ul>'


def _slug(value):
    value = value.lower().replace('ł', 'l')
    return ''.join(char for char in unicodedata.normalize('NFKD', value) if not unicodedata.combining(char)).replace(' ', '-')


@lru_cache(maxsize=1)
def _teryt():
    data = json.loads(GUS_TERYT.read_text(encoding='utf-8'))
    counties = {code: name for code, name, *_ in data['counties']}
    municipalities = {code for code, *_ in data['municipalities']}
    return counties, municipalities, data['source_url']


def _groups(items):
    groups = {key: {} for key in ('tematy', 'firmy', 'regiony', 'powiaty', 'branze', 'zdarzenia')}
    for event in items:
        company = event['company_path'].strip('/').split('/')[-1]
        region = event['region']
        sector = event['sector_slug']
        groups['firmy'].setdefault(company, (event['company'], event['company_path'], []))[2].append(event)
        region_link = '/' if region == 'Polska' else f'/rynek-pracy/wojewodztwo/{_slug(region)}/'
        groups['regiony'].setdefault(_slug(region), (region, region_link, []))[2].append(event)
        groups['branze'].setdefault(sector, (event['sector'], f'/branze/{sector}/', []))[2].append(event)
        kind = event['kind']
        topic, topic_path = TOPIC_PATHS[kind]
        groups['tematy'].setdefault(topic, (KINDS[kind], topic_path, []))[2].append(event)
        slug = event['path'].strip('/').split('/')[-1]
        groups['zdarzenia'][slug] = (event['title'], event['path'], [event])
        locality = EVENT_MUNICIPALITIES.get(slug)
        if locality and locality[0] == event['city']:
            counties, municipalities, _ = _teryt()
            municipality = locality[1]
            code = municipality[:4]
            if municipality not in municipalities or code not in counties:
                raise ValueError(f'Nieprawidłowy kod TERYT dla {slug}: {municipality}')
            name = counties[code]
            city = name.removeprefix('Powiat m. ')
            county_slug = _slug(city)
            label = name if name == city else f'{city} (miasto na prawach powiatu)'
            groups['powiaty'].setdefault(county_slug, (label, '/alerty/#powiaty', []))[2].append(event)
    return groups


def _entry_rows(items):
    rows = []
    for item in items:
        rows.append(dict(item, is_update=False))
        rows.extend(dict(item, **update, is_update=True) for update in item.get('updates', []))
    return sorted(rows, key=lambda row: (row['date'], row['is_update'], row['path']), reverse=True)


def _rss_date(day):
    return format_datetime(datetime.combine(date.fromisoformat(day), time.min, timezone.utc), usegmt=True)


def _rss(title, channel_path, xml_path, items):
    root = ET.Element('rss', version='2.0')
    channel = ET.SubElement(root, 'channel')
    ET.SubElement(channel, 'title').text = title
    ET.SubElement(channel, 'link').text = ORIGIN + channel_path
    ET.SubElement(channel, 'description').text = 'Opublikowane zdarzenia i udokumentowane aktualizacje w rejestrze Etatografu.'
    ET.SubElement(channel, 'language').text = 'pl-PL'
    ET.SubElement(channel, f'{{{ATOM}}}link', href=ORIGIN + xml_path, rel='self', type='application/rss+xml')
    rows = _entry_rows(items)
    if rows:
        ET.SubElement(channel, 'lastBuildDate').text = _rss_date(rows[0]['date'])
    for row in rows:
        item = ET.SubElement(channel, 'item')
        path = ORIGIN + row['path']
        title = row['title']
        if row['is_update']:
            title = f'{row["company"]} – {title}'
        ET.SubElement(item, 'title').text = title
        ET.SubElement(item, 'link').text = path
        ET.SubElement(item, 'guid', isPermaLink='true').text = path
        ET.SubElement(item, 'pubDate').text = _rss_date(row['date'])
        ET.SubElement(item, 'description').text = escape(row['description']) + ' ' + _a('Źródło', row['source_url'])
        for category in (row['region'], row['sector'], KINDS[row['kind']]):
            ET.SubElement(item, 'category').text = category
    return ET.tostring(root, encoding='unicode', xml_declaration=True) + '\n'


def _csv(items):
    fields = ('path', 'title', 'date', 'updated', 'description', 'company', 'company_path', 'city', 'region', 'sector', 'kind', 'status', 'count', 'min', 'max', 'planned_count', 'scale', 'source_url', 'sources', 'updates')
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\r\n', extrasaction='ignore')
    writer.writeheader()
    for event in items:
        row = dict(event, path=ORIGIN + event['path'], company_path=ORIGIN + event['company_path'])
        for field in ('sources', 'updates'):
            row[field] = json.dumps(row[field], ensure_ascii=False, separators=(',', ':'))
        writer.writerow(row)
    return '\ufeff' + stream.getvalue()


def assets(items):
    result = {'/rss.xml': _rss('Etatograf – zdarzenia i aktualizacje', '/zdarzenia/', '/rss.xml', items)}
    for category, feeds in _groups(items).items():
        for slug, (label, path, events) in feeds.items():
            location = f'/rss/{category}/{slug}.xml'
            result[location] = _rss(f'Etatograf – {label}', path, location, events)
    result[CSV_PATH] = _csv(items)
    result[JSON_PATH] = json.dumps(items, ensure_ascii=False, indent=2) + '\n'
    for start, entries in _weekly_buckets(items):
        result[_chart_path(start)] = _week_chart(start, _week_counts(entries))
    return result


def _alerts(items):
    body = '<h2>Wszystkie zdarzenia i aktualizacje</h2>'
    body += _links([('Główny kanał RSS', '/rss.xml')])
    body += '<p>Skopiuj adres kanału i dodaj go w czytniku RSS. Każdy wpis prowadzi do karty z datą i źródłem.</p>'
    groups = _groups(items)
    for key, heading in [('tematy', 'Rodzaje zdarzeń'), ('regiony', 'Województwa i zdarzenia ogólnopolskie'), ('powiaty', 'Powiaty'), ('branze', 'Branże'), ('firmy', 'Firmy'), ('zdarzenia', 'Pojedyncze zdarzenia')]:
        if not groups[key]:
            continue
        body += f'<h2 id="{key}">{heading}</h2>'
        if key == 'powiaty':
            body += '<p>Kanały obejmują wyłącznie zdarzenia przypisane do potwierdzonej lokalizacji zakładu lub inwestycji. Kody jednostek pochodzą z ' + _a('tablic GUS z kodami TERYT', _teryt()[2]) + '.</p>'
        body += _links((label, f'/rss/{key}/{slug}.xml') for slug, (label, _, _) in sorted(groups[key].items(), key=lambda pair: pair[1][0].casefold()))
    return _page('/alerty/', 'Alerty RSS', 'Wybierz kanał według rodzaju zdarzenia, województwa, powiatu, branży lub firmy.', body)


def _week_path(start):
    year, week, _ = start.isocalendar()
    return f'{WEEKS}{year}-w{week:02d}/'


def _chart_path(start):
    year, week, _ = start.isocalendar()
    return f'/assets/raporty/etatograf-{year}-w{week:02d}.svg'


def _weekly_buckets(items):
    rows = _entry_rows(items)
    today = datetime.now(ZoneInfo('Europe/Warsaw')).date()
    current_week = today - timedelta(days=today.weekday())
    grouped = {}
    for row in rows:
        day = date.fromisoformat(row['date'])
        start = day - timedelta(days=day.weekday())
        if start < current_week:
            grouped.setdefault(start, []).append(row)
    grouped.setdefault(current_week - timedelta(days=7), [])
    return sorted(grouped.items(), reverse=True)


def _week_counts(entries):
    announced = Counter(row['kind'] for row in entries if not row['is_update'])
    return [(label, announced[kind]) for kind, label in KINDS.items()] + [
        ('Aktualizacje', sum(row['is_update'] for row in entries)),
    ]


def _week_chart(start, counts):
    end = start + timedelta(days=6)
    year, week, _ = start.isocalendar()
    summary = ', '.join(f'{label.lower()} {count}' for label, count in counts)
    maximum = max(count for _, count in counts)
    step = max(1, (maximum + 4) // 5)
    limit = max(step * 2, ((maximum + step - 1) // step) * step)
    origin, width = 286, 366
    plot = []
    for value in range(0, limit + 1, step):
        x = origin + value * width / limit
        plot.append(
            f'<line x1="{x:.2f}" y1="115" x2="{x:.2f}" y2="264" stroke="#d7dfd2"/>'
            f'<text x="{x:.2f}" y="286" text-anchor="middle" font-size="13" fill="#4f5e50">{value}</text>'
        )
    for index, ((label, count), color) in enumerate(zip(counts, CHART_COLORS)):
        y = 136 + 38 * index
        length = count * width / limit
        plot.append(
            f'<text x="30" y="{y + 6}" font-size="17">{escape(label)}</text>'
            f'<rect x="{origin}" y="{y - 11}" width="{length:.2f}" height="22" rx="4" fill="{color}"/>'
            f'<text x="{origin + length + 10:.2f}" y="{y + 6}" font-size="17" font-weight="700">{count}</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 363" width="720" height="363" role="img" aria-labelledby="chart-title chart-desc">
<title id="chart-title">Zdarzenia w rejestrze Etatografu – tydzień {week}, {year}</title>
<desc id="chart-desc">{escape(summary)}. Dane dotyczą wpisów, w tym aktualizacji, z okresu {start:%d.%m.%Y}–{end:%d.%m.%Y}.</desc>
<rect x="1" y="1" width="718" height="361" rx="16" fill="#f8f7f0" stroke="#d9dfd0" stroke-width="2"/>
<g font-family="Inter, system-ui, sans-serif" fill="#243428">
<text x="30" y="43" font-size="26" font-weight="700">Zdarzenia w rejestrze Etatografu</text>
<text x="30" y="70" font-size="15" fill="#4f5e50">{start:%d.%m.%Y}–{end:%d.%m.%Y} · tydzień {week} (ISO)</text>
<text x="{origin}" y="101" font-size="13" font-weight="650" fill="#4f5e50">Liczba wpisów</text>
{''.join(plot)}
<path d="M30 306H690" stroke="#d7dfd2"/>
<text x="30" y="330" font-size="12" fill="#4f5e50">Źródło: rejestr zdarzeń Etatografu · etatograf.pl{_week_path(start)}</text>
<text x="30" y="349" font-size="12" fill="#4f5e50">Jednostka: wpis w rejestrze. Aktualizacje policzono osobno.</text>
</g>
</svg>
'''


def _weekly_reports(buckets):
    reports = []
    index = []
    for start, events in buckets:
        end = start + timedelta(days=6)
        period = f'{start:%d.%m.%Y} – {end:%d.%m.%Y}'
        week = start.isocalendar().week
        title = f'Tydzień {week} roku {start.isocalendar().year} – rynek pracy'
        path = _week_path(start)
        index.append((title, path))
        counts = _week_counts(events)
        intro = f'{period}. Zdarzenia ogłoszone i aktualizacje opublikowane w zakończonym tygodniu kalendarza ISO.'
        body = '<dl class="facts">'
        for label, count in counts:
            body += f'<div><dt>{label}</dt><dd>{count}</dd></div>'
        body += '</dl>'
        if events:
            body += '<h2>Zdarzenia i aktualizacje</h2><ul class="link-list">'
            for row in events:
                kind = 'Aktualizacja' if row['is_update'] else KINDS[row['kind']]
                reference = _a('Źródło', row['source_url'])
                body += f'<li><time datetime="{row["date"]}">{row["date"]}</time> · {kind} · {_a(row["title"], row["path"])} · {reference}</li>'
            body += '</ul>'
        else:
            body += '<p>W rejestrze nie ma publikacji dla tego tygodnia.</p>'
        body += '<p class="note">Liczby dotyczą wpisów w rejestrze. Rejestr obejmuje zdarzenia udokumentowane w wyszczególnionych źródłach.</p>'
        chart = _chart_path(start)
        summary = ', '.join(f'{label.lower()} {count}' for label, count in counts)
        body += f'''<figure><img src="{chart}" alt="Liczba wpisów według rodzaju: {escape(summary)}."
width="720" height="363" style="max-width:100%;height:auto">
<figcaption>Wpisy i aktualizacje w tygodniu {week}. Źródło: rejestr zdarzeń Etatografu.
<a download href="{chart}">Pobierz wykres SVG</a>.</figcaption></figure>'''
        body += _links([('Archiwum raportów tygodniowych', WEEKS), ('Pobierz dane', '/dla-mediow/')])
        reports.append(_page(path, title, intro, body))
    reports.insert(0, _page(WEEKS, 'Raporty tygodniowe', 'Ogłoszenia i aktualizacje według zakończonych tygodni kalendarza ISO.', _links(index)))
    return reports


def _submission():
    template = urlencode({'title': 'Etatograf – zgłoszenie', 'body': 'Rodzaj zgłoszenia (nowy wpis / aktualizacja / korekta):\n\nFirma i miejsce: \n\nAdres publicznego źródła: \n\nData komunikatu: \n\nCzego dotyczy zgłoszenie? \n\nAdres karty Etatografu, jeśli dotyczy: '})
    body = f'''<p>Zgłoszenia są publiczne. Podawaj informacje i dokumenty, które można publicznie udostępnić.
Przed opublikowaniem zgłoszenia możesz je przejrzeć na GitHubie po zalogowaniu.</p>
<form data-issue-form action="{ISSUES}" method="get" hidden>
  <p><label for="issue-kind">Rodzaj zgłoszenia</label><br>
    <select id="issue-kind" name="kind" required>
      <option value="">Wybierz rodzaj</option>
      <option>Nowe zdarzenie</option><option>Aktualizacja</option><option>Korekta</option>
    </select></p>
  <p><label for="issue-company">Firma lub zakład</label><br>
    <input id="issue-company" name="company" required></p>
  <p><label for="issue-source">Adres publicznego źródła</label><br>
    <input type="url" id="issue-source" name="source" required placeholder="https://…"></p>
  <p><label for="issue-comment">Komentarz</label><br>
    <textarea id="issue-comment" name="comment" rows="5" cols="56" required aria-describedby="issue-comment-help"></textarea><br>
    <small id="issue-comment-help">Podaj lokalizację, datę komunikatu i adres karty Etatografu, jeśli zgłoszenie jej dotyczy.</small></p>
  <button type="submit">Przejdź do zgłoszenia na GitHubie</button>
</form>
<p data-issue-fallback>{_a('Otwórz formularz zgłoszenia w GitHub Issues', ISSUES + '?' + template)}.</p>
<script defer src="/alert-tools.js"></script>'''
    return _page('/zglos/', 'Zgłoś zdarzenie lub korektę', 'Przekaż publiczne źródło dotyczące zatrudnienia albo wskaż informację wymagającą korekty.', body)


def _media(items, latest_week):
    body = '<h2>Pobierz rejestr zdarzeń</h2>' + _links([('Pobierz CSV', CSV_PATH), ('Pobierz JSON', JSON_PATH)])
    body += f'<p>Eksport obejmuje {len(items)} kart zdarzeń, każdą z datą, etapem, lokalizacją, adresem źródła i aktualizacjami. Pola liczbowe rozróżniają dane potwierdzone, dolne i górne granice oraz zapowiedziany poziom. Puste pole oznacza, że rejestr nie zawiera wartości tego rodzaju.</p>'
    chart = _chart_path(latest_week)
    body += f'''<h2>Wykres za ostatni zakończony tydzień</h2>
<p>{_a('Zobacz ostatni raport tygodniowy', _week_path(latest_week))} lub
<a download href="{chart}">pobierz wykres SVG</a>.</p>'''
    body += '<h2>Jak cytować</h2><p>Podaj nazwę Etatografu, tytuł karty, jej adres i datę dostępu. Jeżeli powołujesz się na liczbę lub cytat, dołącz wskazane w karcie źródło i etap zdarzenia.</p>'
    body += _links([('Zobacz rejestr zdarzeń', '/zdarzenia/'), ('Raporty tygodniowe', WEEKS), ('Metodologia', '/metodologia/')])
    return _page('/dla-mediow/', 'Dane do pobrania i cytowania', 'Rejestr zdarzeń ze źródłami w formatach CSV i JSON oraz zasady cytowania.', body)


def pages(items):
    buckets = _weekly_buckets(items)
    return [_alerts(items), _submission(), _media(items, buckets[0][0]), *_weekly_reports(buckets)]
