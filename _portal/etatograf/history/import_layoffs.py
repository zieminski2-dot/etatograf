"""Import monthly regional statistics from the Polish ministry's SPR1 archives."""

import argparse
from collections import defaultdict
import csv
from datetime import date, datetime
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile
from zoneinfo import ZoneInfo

if __package__:
    from .spr1_forms import read_form
    from .spr1_xlsx import read_xlsx
else:
    from spr1_forms import read_form
    from spr1_xlsx import read_xlsx


HERE = Path(__file__).resolve().parent
FIELDS = [
    "planned_firms", "planned_people", "actual_firms", "actual_people",
    "pending_firms", "pending_people", "unemployed", "vacancies",
]
LABELS = [
    "okres", "TERYT", "obszar",
    "zakłady zgłaszające zwolnienia w miesiącu",
    "osoby objęte zgłoszeniami zwolnień w miesiącu",
    "zakłady dokonujące zwolnień w miesiącu",
    "osoby zwolnione w miesiącu",
    "zakłady zgłaszające zwolnienia według stanu na koniec miesiąca",
    "osoby objęte zgłoszeniami zwolnień według stanu na koniec miesiąca",
    "bezrobotni zarejestrowani na koniec miesiąca",
    "wolne miejsca pracy i miejsca aktywizacji zawodowej zgłoszone w miesiącu",
    "zakres sprawozdania", "sposób wyliczenia", "źródło",
]
REGIONS = {f"{number:02}00" for number in range(2, 33, 2)}
FORMAT_REVISION = 8


def normalize(value):
    if value is None:
        return ""
    value = unicodedata.normalize("NFKD", str(value).strip().casefold().replace("ł", "l"))
    return value.encode("ascii", "ignore").decode()


def header_key(value):
    key = re.sub(r"[^a-z0-9]", "", normalize(value))
    form_code = re.fullmatch(r"d([0-9]+)w([0-9]+)r([0-9]+)", key)
    if form_code:
        section, line, rubric = map(int, form_code.groups())
        return f"d{section}w{line}r{rubric}"
    return key


GEO_HEADERS = (
    {"kodt", "kodteryt", "teryt", "wgm"},
    {"krajnazwawojewodztwanazwapowiatu", "nazwa", "nazwajednostki"},
    {"mc", "miesiac", "mies"},
    {"rok"},
)


def statutory_columns(layoff_section=4, offer_section=3):
    # SPR1-2026 Opis, §4 and MRPiPS-01 form, tables 1.1, 3 and 4.
    # D4 columns 1–4 are monthly and 5–8 are end-of-month. Both have
    # public/private pairs. D4 row 3 (zwolnienia monitorowane) is excluded.
    columns = (
        ("D4W001R01", "D4W001R03"),
        ("D4W001R02", "D4W001R04"),
        ("D4W002R01", "D4W002R03"),
        ("D4W002R02", "D4W002R04"),
        ("D4W001R05", "D4W001R07"),
        ("D4W001R06", "D4W001R08"),
        ("D1W001R05",),
        (f"D{offer_section}W001R01",),
    )
    return tuple(tuple(f"D{layoff_section}{cell[2:]}" for cell in pair) for pair in columns[:6]) + columns[6:]


# Only entries checked against the corresponding official forms belong here.
# In 2009 the labels are "z przyczyn dotyczących zakładu pracy" in section 3.
# In 2010–2026 the layouts use "grupowe" in section 4.
SCHEMAS = {str(year): statutory_columns() for year in range(2010, 2027)}
SCHEMAS["2009"] = statutory_columns(3, 2)
REGION_NAMES = dict(zip(sorted(REGIONS), (
    "dolnośląskie", "kujawsko-pomorskie", "lubelskie", "lubuskie", "łódzkie", "małopolskie",
    "mazowieckie", "opolskie", "podkarpackie", "podlaskie", "pomorskie", "śląskie",
    "świętokrzyskie", "warmińsko-mazurskie", "wielkopolskie", "zachodniopomorskie",
)))
AREA_NAMES = {"0000": "Polska", **REGION_NAMES}


def read_json(path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write(path, contents):
    if path.exists() and path.read_bytes() == contents:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(contents)
            temporary.close()
            staged.chmod(0o644)
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def save_json(path, value):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    atomic_write(path, (data + "\n").encode("utf-8"))


def fetch_archive(year, source, cache, offline):
    archive = cache / f"{year}.zip"
    metadata_path = cache / f"{year}.http.json"
    if offline:
        if not archive.is_file():
            raise FileNotFoundError(f"Missing cached archive {archive}")
        return archive

    cache_info = read_json(metadata_path, {})
    headers = {"User-Agent": "Etatograf/1.0 (official SPR1 statistics)"}
    if archive.is_file() and cache_info.get("source") == source:
        if cache_info.get("etag"):
            headers["If-None-Match"] = cache_info["etag"]
        if cache_info.get("last_modified"):
            headers["If-Modified-Since"] = cache_info["last_modified"]

    for attempt in range(3):
        try:
            with NamedTemporaryFile(dir=cache, delete=False) as temporary:
                staged = Path(temporary.name)
                try:
                    with urlopen(Request(source, headers=headers), timeout=90) as response:
                        shutil.copyfileobj(response, temporary)
                        response_info = {
                            "source": source, "etag": response.headers.get("ETag"),
                            "last_modified": response.headers.get("Last-Modified"),
                        }
                    temporary.close()
                    with ZipFile(staged) as container:
                        if not any(PurePosixPath(name).suffix.lower() in {".xlsx", ".xls", ".csv"}
                                   for name in container.namelist()):
                            raise ValueError(f"{source}: ZIP lacks a data file")
                    os.replace(staged, archive)
                    save_json(metadata_path, response_info)
                finally:
                    staged.unlink(missing_ok=True)
            return archive
        except HTTPError as error:
            if error.code == 304 and archive.is_file():
                return archive
            if error.code not in {408, 429, 500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def csv_tables(blob):
    for encoding in ("utf-8-sig", "cp1250"):
        try:
            contents = blob.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("Unrecognized CSV encoding")
    dialect = csv.Sniffer().sniff(contents[:65536], delimiters=";,\t")
    yield "CSV", csv.reader(StringIO(contents), dialect)


def workbook_tables(blob, suffix, schema):
    def wanted_columns(row):
        mapping = column_mapping(row, schema)
        if mapping is None:
            return None
        geo, columns = mapping
        return {col for col in geo if col is not None} | {col for group in columns for col in group}

    if suffix == ".csv":
        yield from csv_tables(blob)
    elif suffix == ".xlsx":
        yield from read_xlsx(blob, wanted_columns)
    else:
        import xlrd

        book = xlrd.open_workbook(file_contents=blob, on_demand=True)
        try:
            for sheet in book.sheets():
                yield sheet.name, (sheet.row_values(num) for num in range(sheet.nrows))
        finally:
            book.release_resources()


def numeric(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and int(value) == value:
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
        return int(value)
    raise ValueError(f"Expected an integer, got {value!r}")


def optional_count(value):
    if value is None or value == "":
        return None
    count = numeric(value)
    if count < 0:
        raise ValueError(f"Unexpected negative count {count}")
    return count


def column_mapping(row, schema):
    keys = [header_key(value) for value in row]
    geo = [[index for index, value in enumerate(keys) if value in matches] for matches in GEO_HEADERS]
    if not all(len(geo[i]) == 1 for i in (0, 2, 3)) or len(geo[1]) > 1:
        return None
    positions = {}
    for names in schema:
        for name in names:
            key = header_key(name)
            if keys.count(key) != 1:
                raise ValueError(f"Missing or duplicated SPR1 header {name}")
            positions[name] = keys.index(key)
    return tuple(found[0] if found else None for found in geo), [[positions[name] for name in names] for names in schema]


def area_names(container):
    names = dict(AREA_NAMES)
    for member in container.namelist():
        path = PurePosixPath(member)
        if not path.name.casefold().startswith("kodt") or path.suffix.lower() != ".xlsx":
            continue
        for _, rows in read_xlsx(container.read(member), lambda row: None):
            header = [header_key(cell) for cell in next(rows, ())]
            if not {"kodt", "nazwa", "nazwadod"} <= set(header):
                raise ValueError(f"{member}: Unexpected TERYT lookup headers")
            code_col, name_col, qualifier_col = [header.index(key) for key in ("kodt", "nazwa", "nazwadod")]
            for row in rows:
                if len(row) <= max(code_col, name_col) or row[code_col] in ("", None):
                    continue
                code = f"{numeric(row[code_col]):04d}"
                if code in AREA_NAMES:
                    continue
                name = row[name_col]
                if not isinstance(name, str) or not name.strip():
                    raise ValueError(f"{member}: Missing name for TERYT {code}")
                name = name.strip()
                qualifier = row[qualifier_col] if qualifier_col < len(row) else None
                if normalize(qualifier).startswith("miasto") and not name.lower().startswith("m. "):
                    name = f"m. {name}"
                if code in names and names[code] != name:
                    raise ValueError(f"{member}: Conflicting names for TERYT {code}")
                names[code] = name
    return names


def parse_table(rows, schema, year, months, names):
    for _, row in zip(range(20), rows):
        mapping = column_mapping(row, schema)
        if mapping:
            break
    else:
        return False

    (code_col, name_col, month_col, year_col), columns = mapping
    for row in rows:
        if isinstance(row, dict):
            value_at = row.get
            cells = row.values()
        else:
            value_at = lambda column: row[column] if column is not None and column < len(row) else None
            cells = row
        if not any(value is not None and value != "" for value in cells):
            continue
        try:
            code = f"{numeric(value_at(code_col)):04d}"
            name = value_at(name_col) or names.get(code)
            month = numeric(value_at(month_col))
            if not 1 <= month <= 12 or numeric(value_at(year_col)) != int(year):
                raise ValueError(f"Unexpected report period {(value_at(year_col), month)}")
            if code != "0000" and (len(code) != 4 or code[:2] + "00" not in REGIONS):
                raise ValueError(f"Invalid TERYT {code}")
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"Missing area name for {code}")
            counts = [tuple(optional_count(value_at(col)) for col in group)
                      for group in columns]
            values = [sum(group) if group and None not in group else None for group in counts]
        except (ValueError, IndexError) as error:
            raise ValueError(f"Invalid data row {[value_at(col) for col in mapping[0]]}: {error}") from error

        period = f"{year}-{month:02}"
        if code in months[period]:
            raise ValueError(f"Duplicate area {code} in {period}")
        name = "Polska" if code == "0000" and normalize(name) == "polska" else name.strip()
        months[period][code] = [name, *values]
    return True


def parse_archive(archive, year):
    months = defaultdict(dict)
    with ZipFile(archive) as container:
        schema = read_form(container, lambda text: " ".join(normalize(text).split()), SCHEMAS.get(year, ()))
        unavailable = [field for field, names in zip(FIELDS, schema) if not names]
        if unavailable:
            print(f"{year}: Context fields unavailable: {', '.join(unavailable)}", file=sys.stderr)
        names = area_names(container)
        for member in container.namelist():
            path = PurePosixPath(member)
            suffix = path.suffix.lower()
            if suffix not in {".xlsx", ".xls", ".csv"} or path.name.casefold().startswith(("~$", "._", "kodt")):
                continue
            for title, rows in workbook_tables(container.read(member), suffix, schema):
                try:
                    parse_table(rows, schema, year, months, names)
                except ValueError as error:
                    raise ValueError(f"{member} / {title}: {error}") from error
    if not months:
        raise ValueError(f"{year}: No data tables match the verified SPR1 layout")
    aggregated = {}
    for period, areas in months.items():
        counties_by_region = defaultdict(list)
        for code, row in areas.items():
            if code not in AREA_NAMES:
                counties_by_region[code[:2] + "00"].append(row)
        counties = [row for rows in counties_by_region.values() for row in rows]
        if set(counties_by_region) != REGIONS or len(counties) < 375:
            raise ValueError(f"{period}: Incomplete geographic coverage ({len(counties)} counties)")
        missing_country = "0000" not in areas
        if missing_country:
            areas["0000"] = sum_counties("Polska", counties)
        missing_regions = REGIONS - areas.keys()
        for code in missing_regions:
            areas[code] = sum_counties(REGION_NAMES[code], counties_by_region[code])
        if missing_country or missing_regions:
            aggregated[period] = sorted(missing_regions | ({"0000"} if missing_country else set()))
        if any(value is None for value in areas["0000"][1:7]):
            raise ValueError(f"{period}: Missing national figures for group layoffs")
    return dict(months), aggregated


def sum_counties(name, rows):
    columns = list(zip(*rows))[1:]
    return [name, *(sum(column) if None not in column else None for column in columns)]


def import_year(year, source, cache, offline):
    archive = fetch_archive(year, source, cache, offline)
    with archive.open("rb") as handle:
        digest = sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    parsed_path = cache / f"{year}.parsed.json"
    parsed = read_json(parsed_path, {})
    if parsed.get("sha256") == digest.hexdigest() and parsed.get("revision") == FORMAT_REVISION:
        return parsed["data"], parsed["aggregated"]
    data, aggregated = parse_archive(archive, year)
    save_json(parsed_path, {"sha256": digest.hexdigest(), "revision": FORMAT_REVISION, "data": data, "aggregated": aggregated})
    return data, aggregated


def update_periods(data, shard, periods, source, publication_date, aggregated):
    missing_months = sorted(shard.keys() - data.keys())
    if missing_months:
        print(f"{source}: Keeping periods absent from refresh: {', '.join(missing_months)}", file=sys.stderr)
    for month, regions in data.items():
        previous = shard.get(month, {})
        if previous and not previous.keys() <= regions.keys():
            raise ValueError(f"{month}: Refresh omits areas already published")
        metadata = periods.get(month)
        for code, record in previous.items():
            if any(old is not None and new is None for old, new in zip(record, regions[code])):
                raise ValueError(f"{month}: Refresh omits values already published for TERYT {code}")
        summed_areas = aggregated.get(month, [])
        aggregation = ("county_sum" if "0000" in summed_areas
                       else "county_sum_regions" if summed_areas else None)
        unchanged = regions == previous and metadata and metadata.get("aggregation") == aggregation
        same_summed_areas = metadata and metadata.get("summed_areas", []) == summed_areas
        if unchanged and same_summed_areas and metadata["source"] == source:
            continue
        periods[month] = {
            "published": metadata["published"] if metadata else publication_date,
            "modified": (metadata["modified"] if unchanged else max(metadata["modified"], publication_date))
                        if metadata else publication_date,
            "source": source,
            "article": metadata.get("article", True) if metadata else True,
        }
        if aggregation:
            periods[month]["aggregation"] = aggregation
            periods[month]["summed_areas"] = summed_areas
        shard[month] = regions


def store_export(output, index, shards):
    buffer = StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(LABELS)
    for period in sorted(index["periods"]):
        for code, record in sorted(shards[period[:4]][period].items()):
            metadata = index["periods"][period]
            scope = ("zwolnienia z przyczyn dotyczących zakładu pracy"
                     if period.startswith("2009-") else "zwolnienia grupowe")
            if "summed_areas" in metadata:
                scope_sum = code in metadata["summed_areas"]
            else:
                # Compatibility with exports written without geographic provenance.
                aggregation = metadata.get("aggregation")
                scope_sum = ((code in REGIONS and aggregation in {"county_sum", "county_sum_regions"})
                             or (code == "0000" and aggregation == "county_sum"))
            calculation = "suma danych powiatowych" if scope_sum else "dane ze sprawozdania"
            writer.writerow((period, code, *record, scope, calculation, metadata["source"]))
    for year, shard in sorted(shards.items()):
        save_json(output / f"{year}.json", shard)
    atomic_write(output / "historia.csv", buffer.getvalue().encode("utf-8-sig"))
    save_json(output / "index.json", index)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sources", type=Path, default=HERE / "layoff-sources.json")
    cli.add_argument("--cache", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--years", nargs="+", metavar="YEAR")
    cli.add_argument("--offline", action="store_true", help="Use YYYY.zip files from --cache")
    cli.add_argument("--publication-date", type=date.fromisoformat)
    args = cli.parse_args()
    publication_date = (args.publication_date or datetime.now(ZoneInfo("Europe/Warsaw")).date()).isoformat()
    sources = read_json(args.sources)["years"]
    years = sorted(set(args.years or sources))
    if not years or any(not re.fullmatch(r"20[0-9]{2}", year) or year not in sources for year in years):
        cli.error("Select years included in the sources manifest")

    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    index = read_json(args.output / "index.json", {"version": 1, "fields": FIELDS, "periods": {}})
    if index["version"] != 1 or index["fields"] != FIELDS:
        raise ValueError("Incompatible published layoff index")
    periods = index["periods"]
    shards = {year: read_json(args.output / f"{year}.json") for year in {p[:4] for p in periods}}
    for period in periods:
        if "0000" not in shards[period[:4]].get(period, {}):
            raise ValueError(f"{period}: The existing published shard is incomplete")

    errors = []
    for year in years:
        try:
            data, aggregated = import_year(year, sources[year], args.cache, args.offline)
            shard = shards.get(year, {}).copy()
            revised = periods.copy()
            update_periods(data, shard, revised, sources[year], publication_date, aggregated)
            shards[year] = shard
            periods = revised
            print(f"{year}: {len(data)} months, {len(next(iter(data.values())))} areas per month")
        except Exception as error:
            errors.append(year)
            print(f"{year}: {error}", file=sys.stderr)

    if len(errors) < len(years):
        index["periods"] = periods
        store_export(args.output, index, shards)
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
