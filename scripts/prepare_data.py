import argparse
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.loader import build_catalog, load_records


def main():
    parser = argparse.ArgumentParser(description="Готовит локальный справочник замен.")
    parser.add_argument("inputs", nargs="*", type=Path, default=sorted((PROJECT_ROOT / "data").glob("*.xlsx")))
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "data/processed/replacements.json")
    args = parser.parse_args()
    if not args.inputs:
        parser.error("не найдено исходных XLSX")
    records = load_records(args.inputs)
    catalog = build_catalog(records)
    if not catalog["replacements"].map(bool).any():
        parser.error("не найдено ни одной замены")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=args.output.parent, delete=False, mode="w", encoding="utf-8") as temp:
        catalog.to_json(temp, orient="records", force_ascii=False)
    Path(temp.name).replace(args.output)
    print(f"Строк после очистки: {len(records)}. Уникальных пар до разделения вариантов: {len(catalog)}.")
    print(args.output)


if __name__ == "__main__":
    main()
