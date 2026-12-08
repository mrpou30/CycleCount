import os
import zipfile
from pathlib import Path

INPUT_FILE = Path("master.txt")
OUTPUT_CSV_NAME = "master.csv"
OUTPUT_ZIP = Path("master.zip")


def extract_pair(raw_line: str):
    s = raw_line.replace("\ufeff", "").strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1].strip()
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


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"File {INPUT_FILE} tidak ditemukan di root repositori.")

    pairs = []
    with INPUT_FILE.open("r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            pair = extract_pair(line)
            if pair:
                pairs.append(pair)

    if not pairs:
        raise RuntimeError(
            "Tidak ada baris berformat SKU|Barcode yang berhasil diekstrak dari master.txt."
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
