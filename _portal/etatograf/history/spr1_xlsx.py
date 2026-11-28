"""Read only the selected data columns of very wide official SPR1 XLSX files."""
from io import BytesIO
import posixpath
import re
from xml.etree import ElementTree as ET
from xml.parsers import expat
from zipfile import ZipFile


NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
T = lambda name: f"{{{NS}}}{name}"
XML_CELL = re.compile(r"([A-Z]+)[0-9]+\Z")


def column_index(letters):
    index = 0
    for character in letters:
        index = 26 * index + ord(character) - 64
    return index - 1


def sheet_values(stream, strings, wanted_columns):
    result = []
    columns = {}
    by_index = None
    row = {}
    column = None
    index = -1
    value_type = ""
    cell = None
    active = False

    def start(tag, attrs):
        nonlocal row, column, index, value_type, cell, active
        if tag == "row":
            row = {}
            index = -1
        elif tag == "c":
            address = attrs.get("r")
            if address:
                match = XML_CELL.fullmatch(address)
                if not match:
                    raise ValueError(f"Invalid XLSX cell address {address}")
                letters = match[1]
                if letters not in columns:
                    columns[letters] = column_index(letters)
                index = columns[letters]
            else:
                index += 1
            column = index if by_index is None or index in by_index else None
            if column is not None:
                value_type = attrs.get("t", "n")
                cell = []
        elif tag in ("v", "t") and column is not None:
            active = True

    def characters(value):
        if active:
            cell.append(value)

    def end(tag):
        nonlocal column, active, by_index
        if tag in ("v", "t"):
            active = False
        elif tag == "c":
            if column is not None and cell:
                value = "".join(cell)
                if value_type == "s":
                    value = strings[int(value)]
                elif value_type == "n" and "." in value:
                    value = float(value)
                row[column] = value
            column = None
        elif tag == "row":
            if by_index is None:
                # Header detection sees every column, then data rows retain
                # only relevant cells and keep their original column numbers.
                values = tuple(row.get(i) for i in range(max(row, default=-1) + 1))
                by_index = wanted_columns(values)
                result.append(values)
            else:
                result.append(row)

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = characters
    for block in iter(lambda: stream.read(1024 * 256), b""):
        parser.Parse(block, False)
        yield from result
        result.clear()
    parser.Parse(b"", True)
    yield from result


def read_xlsx(blob, wanted_columns):
    with ZipFile(BytesIO(blob)) as book:
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        targets = {item.attrib["Id"]: item.attrib["Target"] for item in rels
                   if item.attrib["Type"].endswith("/worksheet")
                   and item.attrib.get("TargetMode") != "External"}
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = ET.fromstring(book.read("xl/sharedStrings.xml"))
            strings = ["".join(text.text or "" for text in item.iter(T("t"))) for item in shared]
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        for sheet in workbook.iter(T("sheet")):
            target = targets[sheet.attrib[f"{{{REL}}}id"]]
            path = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            with book.open(path) as stream:
                yield sheet.attrib["name"], sheet_values(stream, strings, wanted_columns)
