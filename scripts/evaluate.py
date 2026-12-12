"""Grouped evaluation against actual replacement texts from the workbooks."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.loader import load_catalog
from core.normalize import normalize
from core.replacements import ReplacementIndex


def group_key(text):
    return " ".join(normalize(text).replace(",", " ").replace(";", " ").split()).strip(" .")


def split_groups(catalog):
    keys = sorted(set(catalog["name"].map(group_key)),
                  key=lambda key: hashlib.sha256(("mtr-2026-v1|" + key).encode()).digest())
    fifth = len(keys) // 5
    return {"train": set(keys[2 * fifth:]), "dev": set(keys[fifth:2 * fifth]), "test": set(keys[:fifth])}


def evaluate(index, frame, checked):
    counts = dict(queries=0, reachable=0, hit3=0, single=0, hit1_single=0, abstained=0,
                  correct_unreachable_abstentions=0, known_conflicts=0)
    available = {normalize(name) for _, name in index.pairs}
    for _, rows in frame.groupby(frame["name"].map(group_key), sort=True):
        expected = {normalize(name) for variants in rows["replacements"] for name in variants}
        if not expected:
            continue
        query = min(rows["name"])
        response = index.search(query, checked=checked)
        found = [normalize(result.name) for result in response.results]
        reachable = bool(expected & available)
        counts["queries"] += 1
        counts["reachable"] += reachable
        counts["hit3"] += bool(expected.intersection(found))
        counts["single"] += len(expected) == 1
        counts["hit1_single"] += len(expected) == 1 and bool(found) and found[0] in expected
        counts["abstained"] += not found
        counts["correct_unreachable_abstentions"] += not reachable and not found
        counts["known_conflicts"] += sum(False in result.comparison.values() for result in response.results)
    return counts


def main():
    parser = argparse.ArgumentParser(description="Сравнение базового TF-IDF и поиска с проверкой параметров.")
    parser.add_argument("--split", choices=("dev", "test"), default="test")
    args = parser.parse_args()
    catalog = load_catalog(sorted((PROJECT_ROOT / "data").glob("*.xlsx")))
    groups = split_groups(catalog)
    keys = catalog["name"].map(group_key)
    train = catalog[keys.isin(groups["train"])]
    heldout = catalog[keys.isin(groups[args.split])]
    index = ReplacementIndex(train)
    print(json.dumps({"split": args.split, "groups": {k: len(v) for k, v in groups.items()},
                      "baseline": evaluate(index, heldout, False),
                      "checked": evaluate(index, heldout, True)}, indent=2))


if __name__ == "__main__":
    main()
