"""Editorial register of employment decisions and their documented updates."""

from datetime import date
from html import escape
import json
from pathlib import Path


DATA = Path(__file__).resolve().parents[2] / "data" / "portal-events.json"
ATLAS_IDS = {
    "kruk-2026-zwolnienia-grupowe": "204566",
    "telmex-biskupiec-2026-plan-likwidacji": "301465",
    "tn-polska-krasnik-2026-zwolnienia-grupowe": "301439",
    "grupa-swit-raciborz-2026-wznowienie-produkcji": "301448",
    "amazon-dobromierz-2026-centrum-logistyczne": "301151",
    "veolia-warszawa-2026-zmiana-warunkow-pracy": "301104",
    "velobank-2026-zwolnienia-grupowe": "300752",
}
KINDS = {
    "loss": "Zwolnienia",
    "gain": "Nowe miejsca pracy",
    "terms": "Zmiana warunków pracy",
}
MONTHS = (
    "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
    "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
)


def _read_data():
    return json.loads(DATA.read_text(encoding="utf-8"))


def _link(label, url):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def _link_list(links):
    return '<ul class="link-list">' + "".join(
        f"<li>{_link(label, url)}</li>" for label, url in links
    ) + "</ul>"


def _p(text, css_class=""):
    class_attr = f' class="{css_class}"' if css_class else ""
    return f"<p{class_attr}>{escape(text)}</p>"


def _facts(pairs):
    return '<dl class="facts">' + "".join(
        f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in pairs
    ) + "</dl>"


def _date_label(value):
    day = date.fromisoformat(value)
    return f"{day.day} {MONTHS[day.month - 1]} {day.year} r."


def _date_time(value):
    return f'<time datetime="{escape(value)}">{_date_label(value)}</time>'


def _number(value):
    return f"{value:,}".replace(",", "\u00a0")


def _scale(event):
    if "confirmed" in event:
        return f"{_number(event['confirmed'])} osób — potwierdzone zwolnienia"
    if "upper" in event:
        return f"do {_number(event['upper'])} osób — górna granica planu"
    if "above" in event:
        return f"ponad {_number(event['above'])} miejsc — zapowiedź"
    if "planned" in event:
        return f"{_number(event['planned'])} osób — zgłoszony lub ogłoszony plan"
    return "Brak opublikowanej liczby"


def _event_path(event):
    return f"/zdarzenia/{event['slug']}/"


def _company_path(event):
    return f"/firmy/{event['company']}/"


def _plant_path(event):
    return f"/zaklady/{event['plant']}/"


def _sector_path(slug):
    return f"/branze/{slug}/"


def _event_rss(event):
    return f"/rss/zdarzenia/{event['slug']}.xml"


def _location(event):
    if event["city"]:
        return f"{event['city']} · {event['region']}"
    return event["region"]


def _updates(event):
    return sorted(event.get("updates", ()), key=lambda row: row["date"], reverse=True)


def _last_date(event):
    return max([event["date"]] + [row["date"] for row in event.get("updates", ())])


def _ordered(events):
    return sorted(events, key=lambda row: (_last_date(row), row["date"]), reverse=True)


def _source_pairs(data, keys):
    return [tuple(data["sources"][key]) for key in dict.fromkeys(keys)]


def _page(path, title, description, body, sources=()):
    return dict(
        path=path, title=title, description=description, section="firmy",
        body=body, sources=list(sources),
    )


def _filter_select(name, label, options):
    option_html = ['<option value="">Wszystkie</option>']
    option_html.extend(
        f'<option value="{escape(value)}">{escape(text)}</option>' for value, text in options
    )
    return (
        f'<label>{label} <select name="{name}">'
        + "".join(option_html)
        + "</select></label>"
    )


def _filters(data, events):
    regions = sorted({event["region"] for event in events})
    sectors = sorted(
        {(event["sector"], data["sectors"][event["sector"]]) for event in events},
        key=lambda pair: pair[1],
    )
    stages = sorted({event["stage"] for event in events})
    kinds = [pair for pair in KINDS.items() if any(event["kind"] == pair[0] for event in events)]
    fields = [
        '<label>Szukaj <input type="search" name="query" placeholder="Firma, miasto lub opis"></label>',
        _filter_select("region", "Województwo lub zasięg", [(region, region) for region in regions]),
        _filter_select("sector", "Branża", sectors),
        _filter_select("stage", "Etap", [(stage, stage) for stage in stages]),
    ]
    if len(kinds) > 1:
        fields.append(_filter_select("kind", "Rodzaj zdarzenia", kinds))
    fields.extend([
        '<label>Od <input type="date" name="from"></label>',
        '<label>Do <input type="date" name="to"></label>',
        '<label>Porządek tabeli <select name="order"><option value="announced">Najnowsze ogłoszenia</option><option value="updated">Ostatnio zaktualizowane</option></select></label>',
        '<button type="reset">Wyczyść filtry</button>',
    ])
    return (
        '<form class="event-filters" data-event-filters hidden>'
        '<fieldset><legend>Filtruj według daty ostatniej informacji, miejsca i etapu</legend>'
        + " ".join(fields)
        + '</fieldset><p class="note" role="status"></p></form>'
    )


def _table(data, events, caption, filterable=False):
    rows = []
    ordered = sorted(events, key=lambda row: row["date"], reverse=True) if filterable else _ordered(events)
    for event in ordered:
        company = data["companies"][event["company"]]["name"]
        latest = _updates(event)
        source_keys = list(event["sources"])
        if latest:
            source_keys.append(latest[0]["source"])
        sources = _source_pairs(data, source_keys)
        cells = [
            _date_time(event["date"]) + ("<br><small>Aktualizacja: " + _date_time(_last_date(event)) + "</small>" if _last_date(event) != event["date"] else ""),
            _link(event["title"], _event_path(event)),
            escape(_location(event)),
            escape(KINDS[event["kind"]]) + " · " + escape(event["stage"]),
            escape(_scale(event)),
            "<br>".join(_link(label, url) for label, url in sources),
        ]
        attrs = {
            "search": " ".join((company, event["description"], data["sectors"][event["sector"]])),
            "region": event["region"],
            "sector": event["sector"],
            "stage": event["stage"],
            "kind": event["kind"],
            "date": _last_date(event),
            "announced": event["date"],
        }
        row_attrs = "".join(f' data-{key}="{escape(value)}"' for key, value in attrs.items())
        rows.append(
            f"<tr{row_attrs}><td>{cells[0]}</td><th scope=\"row\">{cells[1]}</th>"
            + "".join(f"<td>{cell}</td>" for cell in cells[2:])
            + "</tr>"
        )
    headers = (
        "Ogłoszenie i aktualizacja", "Zdarzenie", "Lokalizacja", "Rodzaj i etap",
        "Skala", "Źródła",
    )
    thead = "<thead><tr>" + "".join(
        f'<th scope="col">{escape(label)}</th>' for label in headers
    ) + "</tr></thead>"
    filters = _filters(data, events) if filterable else ""
    script = '<script defer src="/events-filter.js"></script>' if filterable else ""
    empty = (
        '<p class="note" data-event-empty hidden>Brak zdarzeń odpowiadających filtrom.</p>'
        if filterable else ""
    )
    return (
        '<section class="event-register" aria-label="Rejestr zdarzeń">'
        + filters + '<div class="table-scroll">'
        + f'<table class="data-table"><caption>{escape(caption)}</caption>'
        + thead + "<tbody>" + "".join(rows) + "</tbody></table></div>"
        + empty + "</section>" + script
    )


def _update_html(data, event, update, include_event=False):
    label, url = data["sources"][update["source"]]
    event_link = f'<p>{_link(event["title"], _event_path(event))}</p>' if include_event else ""
    anchor = f' id="aktualizacja-{escape(update["date"])}"' if not include_event else ""
    return (
        f'<article{anchor}>'
        f'<h3>{escape(update["title"])}</h3>'
        f'<p>{_date_time(update["date"])}</p>'
        + _p(update["description"])
        + event_link
        + f'<p>{_link(label, url)}</p></article>'
    )


def _event_page(data, event):
    related = [
        (data["companies"][event["company"]]["name"], _company_path(event)),
        (data["sectors"][event["sector"]], _sector_path(event["sector"])),
    ]
    if "plant" in event:
        related.append((f"Zakład · {event['city']}", _plant_path(event)))
    related.append(("Wszystkie aktualizacje", "/zwolnienia/aktualizacje/"))
    related.append(("RSS tego zdarzenia", _event_rss(event)))
    facts = [
        (event.get("date_label", "Data pierwszej publicznej informacji"), _date_label(event["date"])),
        ("Lokalizacja", _location(event)),
        ("Rodzaj", KINDS[event["kind"]]),
        ("Ostatni udokumentowany etap", event["stage"]),
        ("Skala", _scale(event)),
        ("Termin", event["scheduled"]),
    ]
    if "confirmed" not in event:
        label = (
            "Liczba potwierdzonych nowych miejsc"
            if event["kind"] == "gain" else "Liczba potwierdzonych zwolnień"
        )
        facts.append((label, "Brak potwierdzonej liczby"))
    body = _p(event["description"], "lead") + _facts(facts)
    body += "<h2>Co wiadomo</h2>" + "".join(_p(detail) for detail in event["details"])
    if _updates(event):
        body += "<h2>Historia zdarzenia</h2>" + "".join(
            _update_html(data, event, update) for update in _updates(event)
        )
    body += "<h2>Powiązane strony i alert</h2>" + _link_list(related)
    return _page(
        _event_path(event), event["title"], event["description"],
        body, _source_pairs(data, event["sources"]),
    )


def _company_pages(data):
    for slug, company in data["companies"].items():
        events = [event for event in data["events"] if event["company"] == slug]
        name = company["name"]
        plants = [
            (f"Zakład · {event['city']}", _plant_path(event))
            for event in events if "plant" in event
        ]
        body = _p(company["description"], "lead")
        body += _table(data, events, "Zdarzenia dotyczące pracodawcy")
        body += "<h2>Branże, zakłady i alert</h2>" + _link_list(
            list(dict.fromkeys(
                (data["sectors"][event["sector"]], _sector_path(event["sector"]))
                for event in events
            )) + plants + [("RSS firmy", f"/rss/firmy/{slug}.xml")]
        )
        sources = company.get("sources", []) + [key for event in events for key in event["sources"]]
        yield _page(
            f"/firmy/{slug}/", name, company["description"], body, _source_pairs(data, sources)
        )


def _plant_pages(data):
    for slug, description in data["plants"].items():
        events = [event for event in data["events"] if event.get("plant") == slug]
        latest = _ordered(events)[0]
        title = f"{data['companies'][latest['company']]['name']} · {latest['city']}"
        body = _p(description, "lead") + _facts([
            ("Miejscowość", latest["city"]),
            ("Województwo", latest["region"]),
            ("Ostatni udokumentowany etap", latest["stage"]),
        ])
        body += _table(data, events, "Zdarzenia dotyczące zakładu")
        body += "<h2>Powiązane strony</h2>" + _link_list([
            ("Profil pracodawcy", _company_path(latest)),
            (data["sectors"][latest["sector"]], _sector_path(latest["sector"])),
        ])
        sources = [key for event in events for key in event["sources"]]
        yield _page(_plant_path(latest), title, description, body, _source_pairs(data, sources))


def _sector_pages(data):
    for slug, name in data["sectors"].items():
        events = [event for event in data["events"] if event["sector"] == slug]
        description = f"Udokumentowane zdarzenia dotyczące zatrudnienia w branży „{name}”."
        body = _p(description, "lead") + _table(data, events, name)
        related = list(dict.fromkeys(
            (data["companies"][event["company"]]["name"], _company_path(event))
            for event in events
        ))
        body += "<h2>Pracodawcy</h2>" + _link_list(related)
        yield _page(_sector_path(slug), name, description, body)


def _index_pages(data):
    loss_desc = "Sprawdź publiczne zapowiedzi redukcji, zgłoszenia, potwierdzone zwolnienia i zmiany warunków pracy."
    loss = [event for event in data["events"] if event["kind"] in ("loss", "terms")]
    loss_body = _p(loss_desc, "lead") + _p(
        "„Do” oznacza górną granicę zapowiedzi. Potwierdzone zwolnienia mają własną etykietę. "
        "Wypowiedzenia zmieniające mają osobną kategorię. Rejestr obejmuje zdarzenia z publicznymi źródłami.",
        "note",
    )
    recent = "".join(
        f"<li>{_date_time(_last_date(event))} {_link(event['title'], _event_path(event))}</li>"
        for event in _ordered(loss)[:3]
    )
    loss_body += "<h2>Ostatnie informacje</h2>" + f'<ol class="event-recent">{recent}</ol>'
    loss_body += _p(f"Rejestr obejmuje {len(loss)} zdarzeń u {len({event['company'] for event in loss})} pracodawców.")
    loss_body += _table(data, loss, "Zwolnienia i zmiany warunków pracy", filterable=True)
    loss_body += "<h2>Powiązane strony</h2>" + _link_list([
        ("Aktualizacje zdarzeń", "/zwolnienia/aktualizacje/"),
        ("Nowe miejsca pracy", "/nowe-miejsca-pracy/"),
        ("Metodologia", "/metodologia/"),
    ])
    yield _page("/zwolnienia/", "Zwolnienia grupowe w Polsce", loss_desc, loss_body)

    gain_desc = "Plany zatrudnienia przy nowych inwestycjach, rozbudowie zakładów i otwarciach w Polsce."
    gain = [event for event in data["events"] if event["kind"] == "gain"]
    gain_body = _p(gain_desc, "lead") + _p(
        "Etap inwestycji i skala zatrudnienia są udokumentowane osobno. "
        "Przy inwestycjach w toku liczby opisują zapowiedzi pracodawców i urzędów.",
        "note",
    )
    gain_body += _table(data, gain, "Zapowiedziane nowe miejsca pracy", filterable=True)
    gain_body += "<h2>Powiązane strony</h2>" + _link_list([
        ("Aktualizacje zdarzeń", "/zwolnienia/aktualizacje/"),
        ("Zwolnienia grupowe", "/zwolnienia/"),
    ])
    yield _page("/nowe-miejsca-pracy/", "Nowe miejsca pracy w Polsce", gain_desc, gain_body)

    update_desc = "Kolejne komunikaty o zdarzeniach w rejestrze, z datą, źródłem i odnośnikiem do pierwotnej karty."
    update_body = _p(update_desc, "lead")
    for name, group in (("Zwolnienia i zmiany warunków pracy", loss), ("Nowe miejsca pracy", gain)):
        entries = [(event, update) for event in group for update in _updates(event)]
        entries.sort(key=lambda pair: pair[1]["date"], reverse=True)
        update_body += f"<h2>{name}</h2>" + "".join(
            _update_html(data, event, update, include_event=True) for event, update in entries
        )
    yield _page(
        "/zwolnienia/aktualizacje/", "Aktualizacje rejestru zdarzeń", update_desc, update_body
    )


def pages() -> list[dict]:
    data = _read_data()
    return [
        *_index_pages(data),
        *(_event_page(data, event) for event in _ordered(data["events"])),
        *_company_pages(data),
        *_plant_pages(data),
        *_sector_pages(data),
    ]


def feed_items() -> list[dict]:
    """Return one item per event. Updates retain the original event path and stable anchors."""
    data = _read_data()
    items = []
    for event in _ordered(data["events"]):
        path = _event_path(event)
        sources = _source_pairs(data, event["sources"])
        updates = [
            {
                "path": f"{path}#aktualizacja-{update['date']}",
                "title": update["title"],
                "date": update["date"],
                "description": update["description"],
                "source_url": data["sources"][update["source"]][1],
            }
            for update in _updates(event)
        ]
        items.append(dict(
            path=path, title=event["title"], date=event["date"], description=event["description"],
            company=data["companies"][event["company"]]["name"], company_path=_company_path(event),
            region=event["region"], sector=data["sectors"][event["sector"]], sector_slug=event["sector"],
            city=event["city"], kind=event["kind"], status=event["stage"],
            count=event.get("confirmed"), min=event["above"] + 1 if "above" in event else None,
            max=event.get("upper"), planned_count=event.get("planned"), scale=_scale(event),
            source_url=sources[0][1], sources=sources, updates=updates, updated=_last_date(event),
            rss_path=_event_rss(event), atlas_id=ATLAS_IDS.get(event["slug"]),
        ))
    return items
