"""Extract national monthly layoffs from the Ministry's structural-statistics archives."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
import json
from pathlib import Path
import os
from tempfile import NamedTemporaryFile
import unicodedata
from urllib.request import Request, urlopen
import re
import sys
from zipfile import BadZipFile, ZipFile

import xlrd

def normalize(value):
    if value is None:
        return ""
    normalized = unicodedata.normalize("NFKD", str(value).casefold().replace("ł", "l"))
    return normalized.encode("ascii", "ignore").decode()


def atomic_write(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.close()
            staged.chmod(0o644)
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def fetch_archive(period, url, cache):
    request = Request(url, headers={"User-Agent": "Etatograf historical statistics"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                data = response.read()
            break
        except OSError:
            if attempt == 2:
                raise
    path = cache / f"{period}.zip"
    atomic_write(path, data)
    return path


HERE = Path(__file__).resolve().parent
TITLE = re.compile(r"zgloszenia(?: zwolnien)? i zwolnienia")
SECTORS = ("ogółem", "publiczny", "prywatny")
MONTH_NAMES = (
    "styczen", "luty", "marzec", "kwiecien", "maj", "czerwiec",
    "lipiec", "sierpien", "wrzesien", "pazdziernik", "listopad", "grudzien",
)
FIELDS = (
    "okres", "TERYT", "obszar", "sektor",
    "zakłady zgłaszające zwolnienia w miesiącu",
    "osoby objęte zgłoszeniami w miesiącu",
    "zakłady dokonujące zwolnień w miesiącu",
    "osoby zwolnione w miesiącu",
    "zakłady zgłaszające zwolnienia według stanu na koniec miesiąca",
    "osoby objęte zgłoszeniami według stanu na koniec miesiąca",
    "zakłady dokonujące zwolnień według kolumny na koniec okresu",
    "osoby zwolnione według kolumny na koniec okresu",
    "źródło", "plik źródłowy", "arkusz źródłowy",
)


def key(value):
    return " ".join(normalize(value).split())


def row_text(row):
    return " ".join(key(cell) for cell in row if isinstance(cell, str)).strip()


def find_tables(archive):
    with ZipFile(archive) as container:
        names = [name for name in container.namelist() if name.lower().endswith(".xls")]
        for name in names:
            workbook = xlrd.open_workbook(file_contents=container.read(name), on_demand=True)
            try:
                for sheet in workbook.sheets():
                    rows = [sheet.row_values(index) for index in range(sheet.nrows)]
                    for index, row in enumerate(rows):
                        if TITLE.search(row_text(row)):
                            yield name, sheet.name, rows[index:index + 35]
            finally:
                workbook.release_resources()


def count(value):
    if not isinstance(value, (float, int)) or value < 0 or value != int(value):
        raise ValueError(f"Expected a nonnegative integer, found {value!r}")
    return int(value)


def parse_table(rows, period):
    headings = " ".join(row_text(row) for row in rows[:15])
    if "w okresie sprawozdawczym" not in headings or "w koncu okresu sprawozdawczego" not in headings:
        raise ValueError("Unexpected reporting-period headings")

    labels = ["zakladow", "osob"] * 4
    last_column_missing = False
    for row in rows:
        columns = [index for index, value in enumerate(row) if key(value) in labels]
        actual_labels = [key(row[index]) for index in columns]
        if actual_labels == labels:
            break
        # The archived June 2001 worksheet ends after column 7 (private-
        # sector establishments). Both end-period persons cells are absent.
        if period == "2001-06" and actual_labels == labels[:-1] and columns[-1] == len(row) - 1:
            last_column_missing = True
            break
    else:
        raise ValueError("Expected four pairs of establishments and persons")

    expected = ["z sektora publicznego", "z sektora prywatnego"] * 2
    if not any([key(row[index]) for index in columns[::2]] == expected for row in rows):
        raise ValueError("Unexpected sector headings")

    def values(pattern):
        for index, row in enumerate(rows[1:], 1):
            if re.match(pattern, row_text(row[:columns[0]])):
                for candidate in rows[index:index + 3]:
                    if any(candidate[column] != "" for column in columns):
                        counts = [count(candidate[column]) for column in columns]
                        return counts + [None] if last_column_missing else counts
        raise ValueError(f"Missing source row {pattern}")

    notices = values(r"^zgloszenia zwolnien")
    actual = values(r"^zwolnienia (?:z|grupowe)")
    sectors = [
        notices[i:i + 2] + actual[i:i + 2] + notices[i + 4:i + 6] + actual[i + 4:i + 6]
        for i in (0, 2)
    ]
    total = [None if None in pair else sum(pair) for pair in zip(*sectors)]
    return [total, *sectors]


def load_period(period, url, cache):
    path = cache / f"{period}.zip"
    if not path.exists():
        path = fetch_archive(period, url, cache)
    tables = list(find_tables(path))
    valid = []
    reasons = []
    for member, sheet, rows in tables:
        try:
            parsed = parse_table(rows, period)
            valid.append((" ".join(row_text(row) for row in rows[:10]), [
                [period, "0000", "Polska", sector, *values, url, member, sheet]
                for sector, values in zip(SECTORS, parsed)
            ]))
        except (ValueError, IndexError) as error:
            reasons.append((str(error), [row_text(row) for row in rows if row_text(row)]))
    year, month = period.split("-")
    date_label = f"{MONTH_NAMES[int(month) - 1]} {year}"
    dated = [records for heading, records in valid if date_label in heading]
    if len(dated) == 1:
        return dated[0]
    if len(valid) == 1:
        return valid[0][1]
    if dated and all([row[4:12] for row in records] == [row[4:12] for row in dated[0]] for records in dated[1:]):
        return dated[0]
    matches = [(heading, records[0][4:12]) for heading, records in valid]
    raise ValueError(f"found {len(valid)} valid tables of {len(tables)} candidates: {reasons}; matches: {matches}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--period", action="append")
    args = parser.parse_args()
    sources = json.loads((HERE / "legacy-structural-sources.json").read_text())["months"]
    requested = sorted(args.period or sources)
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    def attempt(period):
        try:
            return load_period(period, sources[period], args.cache_dir)
        except (OSError, ValueError, KeyError, BadZipFile, xlrd.XLRDError) as error:
            return error

    covered = []
    missing = []
    partial = []
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(FIELDS)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for period, result in zip(requested, pool.map(attempt, requested)):
            if isinstance(result, Exception):
                missing.append(period)
                print(f"{period}: {result}", file=sys.stderr)
            else:
                covered.append(period)
                if any(value is None for row in result for value in row[4:12]):
                    partial.append(period)
                writer.writerows(result)
    if not covered:
        raise SystemExit("No months imported")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "first_period": covered[0],
        "last_period": covered[-1],
        "geography": "Polska",
        "months": len(covered),
        "missing_periods": missing,
        "partial_periods": partial,
    }
    atomic_write(args.output, buffer.getvalue().encode())
    atomic_write(args.output.with_suffix(".json"), (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode())
    print(f"Covered {len(covered)}/{len(requested)} months", file=sys.stderr)


if __name__ == "__main__":
    main()
