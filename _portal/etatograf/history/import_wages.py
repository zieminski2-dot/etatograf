"""Import the GUS wage distributions from official, versioned monthly workbooks."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
FIELDS = ["residence_mean", "residence_median", "employer_mean", "employer_median"]


def normalized(text):
    return unicodedata.normalize("NFKD", str(text).lower().replace("ł", "l")).encode("ascii", "ignore").decode()


def source_bytes(info, cache):
    filename = unquote(urlsplit(info["file"]).path.split("/")[-1])
    path = cache / filename
    if not path.exists():
        for attempt in range(3):
            try:
                request = Request(info["file"], headers={"User-Agent": "Etatograf/1.0 (public GUS wage tables)"})
                with urlopen(request, timeout=45) as response:
                    blob = response.read()
                if not blob.startswith(b"PK"):
                    raise ValueError("Expected an XLSX workbook")
                path.write_bytes(blob)
                break
            except (OSError, ValueError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    return path.read_bytes()


def sheet_info(ws):
    head = list(ws.iter_rows(min_row=1,max_row=12,values_only=True))
    for idx, row in enumerate(head):
        labels = [normalized(cell).strip() for cell in row]
        if not all(key in labels for key in ["wojewodztwo","powiat","gmina","typ gminy"]):
            continue
        title = " ".join(normalized(cell) for r in head[:idx] for cell in r if cell is not None)
        area = "residence" if "zamieszkania" in title else "employer" if "siedzib" in title else None
        measure = "mean" if "przecietne" in title else "median" if "mediana" in title else None
        if not (area and measure):
            return None
        value_col = next((i for i,txt in enumerate(labels) if txt in ("w zl","ogolem","razem","zl")),None)
        if value_col is None:
            raise ValueError(f"Unknown amount column in {ws.title}: {labels}")
        return area+"_"+measure, idx+2, [labels.index(k) for k in ["wojewodztwo","powiat","gmina","typ gminy"]], value_col
    return None


def parse(info, cache):
    raw = source_bytes(info, cache)
    book = load_workbook(BytesIO(raw), data_only=True, read_only=True)
    records, tables = defaultdict(lambda: [None]*4), {}
    for ws in book:
        meta = sheet_info(ws)
        if not meta:
            continue
        field, start, idx, col = meta
        if field in tables:
            raise ValueError(f"Duplicate {field} in {ws.title}")
        tables[field] = ws.title
        for row in ws.iter_rows(min_row=start, values_only=True):
            if max(*idx,col) >= len(row):
                continue
            if any(row[i] is None or not str(row[i]).strip().isdigit() for i in idx):
                continue
            w,p,g,k = [int(row[i]) for i in idx]
            if not w or not p or not ((g and k in (1,2,3)) or (not g and not k)):
                continue
            code = f"{w:02}{p:02}" + (f"{g:02}{k}" if g else "")
            v = row[col]
            if isinstance(v,(int,float)) and v>0:
                records[code][FIELDS.index(field)] = int((Decimal(str(v))*100).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
            else:
                records[code]
    book.close()
    if len(records) < 2700 or set(tables) != set(FIELDS):
        raise ValueError(f"{info['period']}: {len(records)} units; found {tables}; sheets {book.sheetnames}")
    meta = dict(info, sha256=sha256(raw).hexdigest(), tables=tables, units=len(records))
    return meta, dict(records)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--available-only", action="store_true", help="Import only workbooks already in the cache")
    args=cli.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    sources=json.loads((HERE/"gus-sources.json").read_text())
    if args.available_only:
        sources=[s for s in sources if (args.cache/unquote(urlsplit(s['file']).path.split('/')[-1])).is_file()]
    if not sources:
        raise ValueError("No source workbooks")
    with ThreadPoolExecutor(max_workers=3) as pool:
        months=list(pool.map(lambda s: parse(s,args.cache), sources))
    args.output.mkdir(parents=True,exist_ok=True)
    regions=defaultdict(dict)
    for i,(_,data) in enumerate(months):
        for code, values in data.items():
            regions[code[:2]].setdefault(code, [None]*len(months))[i]=values
    def write(name,obj):
        (args.output/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n")
    for region,data in sorted(regions.items()):
        write(region+".json",data)
    write("index.json",dict(unit="PLN cents",fields=FIELDS,months=[meta for meta,_ in months],regions=sorted(regions)))
    print(f"{len(months)} months, {len(regions)} regions from {sources[0]['period']} to {sources[-1]['period']}")

if __name__=="__main__":
    main()
