"""Monthly GUS wage tables from the original territorial workbooks."""
import json
from html import escape

from etatograf.features.evidence import _month


def amount(cents):
    if cents is None:
        return 'Brak danych'
    whole = f'{cents // 100:,}'.replace(',', '\u00a0')
    return f'{whole},{cents % 100:02d} zł'


def panel(archive, months, code, name):
    values = json.loads((archive / f'{code[:2]}.json').read_text())[code]
    rows = []
    for month, record in reversed(list(zip(months, values))):
        period = month['period']
        cells = ''.join(f'<td>{amount(cents)}</td>' for cents in (record or [None] * 4))
        rows.append(f'<tr><th scope="row"><time datetime="{period}">{_month(period)}</time></th>{cells}'
                    f'<td><a href="{escape(month["page"])}" aria-label="Publikacja GUS · {_month(period)}">GUS</a></td></tr>')
    headers = ('Miesiąc', 'Średnia mieszkańców', 'Mediana mieszkańców', 'Średnia wg siedziby pracodawcy',
               'Mediana wg siedziby pracodawcy', 'Źródło')
    first, last = months[0]['period'], months[-1]['period']
    return (f'<section id="historia" data-history-code="{code}"><h2>Historia wynagrodzeń · '
            f'<span data-history-place>{escape(name)}</span></h2><p>{_month(first).capitalize()} – {_month(last)}. '
            'Kwoty miesięczne brutto w złotych, w cenach bieżących.</p>'
            '<p data-history-status role="status"></p><div data-history-content>'
            '<figure data-history-figure hidden><figcaption>Mediana wynagrodzeń mieszkańców</figcaption>'
            '<svg data-history-chart viewBox="0 0 640 155" width="640" style="max-width:100%;height:auto" '
            'role="img" aria-label="Zmiany mediany w kolejnych miesiącach. Dokładne wartości w tabeli poniżej."></svg></figure>'
            '<details open><summary>Wynagrodzenia miesiąc po miesiącu</summary><div class="table-scroll">'
            '<table class="data-table"><caption>Średnia i mediana brutto</caption><thead><tr>'
            + ''.join(f'<th scope="col">{label}</th>' for label in headers)
            + '</tr></thead><tbody data-history-rows>' + ''.join(rows) + '</tbody></table></div></details>'
            '<p class="note">Brak danych oznacza, że GUS nie podał kwoty dla tego kodu TERYT i okresu.</p>'
            f'<p><a data-history-download href="/eksport/historia-plac/{code[:2]}.json" download>Pobierz dane województwa (JSON)</a>'
            ' · <a href="/eksport/historia-plac/index.json" download>Spis miesięcy, miar i źródeł</a>. '
            'W plikach JSON kwoty zapisano w groszach.</p></div></section>')
