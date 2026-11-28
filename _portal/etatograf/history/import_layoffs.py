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
    "zakłady zgłaszające zwolnienia grupowe w miesiącu",
    "osoby objęte zgłoszeniami zwolnień grupowych w miesiącu",
    "zakłady dokonujące zwolnień grupowych w miesiącu",
    "osoby zwolnione grupowo w miesiącu",
    "zakłady zgłaszające zwolnienia grupowe według stanu na koniec miesiąca",
    "osoby objęte zgłoszeniami zwolnień grupowych według stanu na koniec miesiąca",
    "bezrobotni zarejestrowani na koniec miesiąca",
    "wolne miejsca pracy i miejsca aktywizacji zawodowej zgłoszone w miesiącu",
]
REGIONS = {f"{number:02}00" for number in range(2, 33, 2)}
FORMAT_REVISION = 4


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
    {"kodt", "kodteryt", "teryt"},
    {"krajnazwawojewodztwanazwapowiatu", "nazwa", "nazwajednostki"},
    {"mc", "miesiac", "mies"},
    {"rok"},
)


def statutory_columns(layoff_section=4):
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
        ("D3W001R01",),
    )
    return tuple(tuple(f"D{layoff_section}{cell[2:]}" for cell in pair) for pair in columns[:6]) + columns[6:]


# Only entries checked against the corresponding official forms belong here.
# In 2009 the labels are "z przyczyn dotyczących zakładu pracy" in section 3.
# In 2010–2026 the layouts use "grupowe" in section 4.
SCHEMAS = {str(year): (*statutory_columns()[:6], (), ()) for year in range(2010, 2025)}
SCHEMAS.update({"2009": (*statutory_columns(3)[:6], (), ()),
                "2025": statutory_columns(), "2026": statutory_columns()})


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
        return {*geo, *(col for group in columns for col in group)}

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
    if not all(len(positions) == 1 for positions in geo):
        return None
    positions = {}
    for names in schema:
        for name in names:
            key = header_key(name)
            if keys.count(key) != 1:
                raise ValueError(f"Missing or duplicated SPR1 header {name}")
            positions[name] = keys.index(key)
    return tuple(found[0] for found in geo), [[positions[name] for name in names] for names in schema]


def parse_table(rows, schema, year, months):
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
            value_at = lambda column: row[column] if column < len(row) else None
            cells = row
        if not any(value is not None and value != "" for value in cells):
            continue
        try:
            code = f"{numeric(value_at(code_col)):04d}"
            name = value_at(name_col)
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
        for member in container.namelist():
            path = PurePosixPath(member)
            suffix = path.suffix.lower()
            if suffix not in {".xlsx", ".xls", ".csv"} or path.name.startswith(("~$", "._")):
                continue
            for title, rows in workbook_tables(container.read(member), suffix, schema):
                try:
                    parse_table(rows, schema, year, months)
                except ValueError as error:
                    raise ValueError(f"{member} / {title}: {error}") from error
    if not months:
        raise ValueError(f"{year}: No data tables match the verified SPR1 layout")
    reference = set(next(iter(months.values())))
    for period, areas in months.items():
        if set(areas) != reference or not (REGIONS | {"0000"}) <= areas.keys() or len(areas) < 390:
            raise ValueError(f"{period}: Incomplete geographic coverage ({len(areas)} areas)")
        if any(value is None for value in areas["0000"][1:7]):
            raise ValueError(f"{period}: Missing national figures for group layoffs")
    return dict(months)


def import_year(year, source, cache, offline):
    archive = fetch_archive(year, source, cache, offline)
    with archive.open("rb") as handle:
        digest = sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    parsed_path = cache / f"{year}.parsed.json"
    parsed = read_json(parsed_path, {})
    if parsed.get("sha256") == digest.hexdigest() and parsed.get("revision") == FORMAT_REVISION:
        return parsed["data"]
    data = parse_archive(archive, year)
    save_json(parsed_path, {"sha256": digest.hexdigest(), "revision": FORMAT_REVISION, "data": data})
    return data


def update_periods(data, shard, periods, source, publication_date):
    missing_months = sorted(shard.keys() - data.keys())
    if missing_months:
        print(f"{source}: Keeping periods absent from refresh: {', '.join(missing_months)}", file=sys.stderr)
    for month, regions in data.items():
        previous = shard.get(month, {})
        if previous and not previous.keys() <= regions.keys():
            raise ValueError(f"{month}: Refresh omits areas already published")
        metadata = periods.get(month)
        if regions == previous and metadata and metadata["source"] == source:
            continue
        periods[month] = {
            "published": metadata["published"] if metadata else publication_date,
            "modified": max(metadata["modified"], publication_date) if metadata else publication_date,
            "source": source,
            "article": metadata.get("article", True) if metadata else True,
        }
        shard[month] = regions


def store_export(output, index, shards):
    buffer = StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(LABELS)
    for period in sorted(index["periods"]):
        for code, record in sorted(shards[period[:4]][period].items()):
            writer.writerow((period, code, *record))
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
            data = import_year(year, sources[year], args.cache, args.offline)
            shard = shards.get(year, {}).copy()
            revised = periods.copy()
            update_periods(data, shard, revised, sources[year], publication_date)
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
