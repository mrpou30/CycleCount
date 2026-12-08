import os
import re
import zipfile
from pathlib import Path

INPUT_FILE = Path("master.xls")
OUTPUT_CSV_NAME = "master.csv"
OUTPUT_ZIP = Path("master.zip")


def clean_cell(val) -> str:
    if val is None:
        return ""
    s = str(val).replace("\ufeff", "").strip()
    # Bersihkan tanda kutip pembungkus jika ada
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1].strip()
    return s


def extract_pair(line: str):
    """Mengambil pasangan (sku, barcode) dari teks 1 kolom berformat SKU|Barcode."""
    s = clean_cell(line)
    if "|" not in s:
        return None
    sku, barcode = s.split("|", 1)
    sku = sku.strip().strip('"')
    barcode = barcode.strip().strip('"')
    if not sku or not barcode:
        return None
    if sku.lower() == "sku" or barcode.lower() == "barcode":
        return None
    return f"{sku}|{barcode}"


def read_lines_from_xls(path: Path) -> list[str]:
    raw = path.read_bytes()
    header = raw[:8]

    # 1. File biner Excel 97-2003 (.xls asli — OLE2 Compound Document)
    if header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        import xlrd

        wb = xlrd.open_workbook(str(path))
        lines = []
        for sheet in wb.sheets():
            for r in range(sheet.nrows):
                if sheet.ncols > 0:
                    val = sheet.cell_value(r, 0)
                    pair = extract_pair(val)
                    if pair:
                        lines.append(pair)
        return lines

    # 2. File .xlsx yang diberi ekstensi .xls (ZIP header)
    if header.startswith(b"PK\x03\x04"):
        import openpyxl

        wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
        lines = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(min_col=1, max_col=1, values_only=True):
                if row and row[0] is not None:
                    pair = extract_pair(row[0])
                    if pair:
                        lines.append(pair)
        wb.close()
        return lines

    # 3. File HTML atau Teks Polos yang diberi ekstensi .xls
    text = raw.decode("utf-8-sig", errors="replace")
    if re.search(r"<html|<table|<tr|<td", text[:2000], re.IGNORECASE):
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(text, "html.parser")
        lines = []
        for td in soup.find_all("td"):
            pair = extract_pair(td.get_text(" ", strip=True))
            if pair:
                lines.append(pair)
        return lines

    # Fallback: teks biasa baris per baris
    lines = []
    for raw_line in text.splitlines():
        pair = extract_pair(raw_line)
        if pair:
            lines.append(pair)
    return lines


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"File {INPUT_FILE} tidak ditemukan di root repositori.")

    pairs = read_lines_from_xls(INPUT_FILE)
    if not pairs:
        raise RuntimeError(
            "Tidak ada baris berformat SKU|Barcode yang berhasil diekstrak dari master.xls."
        )

    csv_content = "\n".join(pairs) + "\n"

    with zipfile.ZipFile(
        OUTPUT_ZIP, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zf:
        zf.writestr(OUTPUT_CSV_NAME, csv_content.encode("utf-8"))

    size_kb = os.path.getsize(OUTPUT_ZIP) / 1024
    print(f"Berhasil: {len(pairs):,} baris SKU|Barcode disimpan ke {OUTPUT_ZIP} ({size_kb:.1f} KB).")


if __name__ == "__main__":
    main()
