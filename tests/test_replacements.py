import pandas as pd

from core.loader import build_catalog, split_replacements
from core.replacements import ReplacementIndex
from scripts.evaluate import group_key, split_groups


def test_each_replacement_is_checked_and_duplicates_share_one_rank():
    source = "Труба бесшовная 89х8 К52"
    index = ReplacementIndex(build_catalog(pd.DataFrame([
        (source, "Труба бесшовная 89х9 К52 или Труба бесшовная 89х8 К52 ГОСТ 1"),
        (source + " ГОСТ 2", "Труба бесшовная 89х8 К52 ГОСТ 1"),
        (source, "Труба бесшовная без размера"),
    ], columns=["name", "replacements_raw"])))
    found = index.search("тр. бесшовнпя 89*8 к52").results
    assert [r.name for r in found] == ["Труба бесшовная 89х8 К52 ГОСТ 1", "Труба бесшовная без размера"]
    assert found[0].comparison["wall_thickness"] is True
    assert found[1].comparison["diameter"] is None
    assert index.search("автомобиль").results == []
    assert index.search("труба бесшовная диаметр 92").results == []


def test_multiline_replacements_keep_internal_standards():
    assert split_replacements("Труба А по ТУ 1 или ТУ 2\nТруба Б") == ["Труба А по ТУ 1 или ТУ 2", "Труба Б"]


def test_group_split_is_order_independent_and_disjoint():
    catalog = pd.DataFrame({"name": ["НКТ 73х5,5", "НКТ 73x5.5"] + [f"Труба {d}х8" for d in range(50, 80)]})
    assert group_key(catalog.name[0]) == group_key(catalog.name[1])
    groups = split_groups(catalog)
    assert groups == split_groups(catalog.iloc[::-1])
    assert groups["train"].isdisjoint(groups["test"] | groups["dev"])
    assert groups["dev"].isdisjoint(groups["test"])
