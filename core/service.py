import pandas as pd

from core.replacements import ReplacementIndex, ReplacementResponse


class NomenclatureService:
    def __init__(self, catalog: pd.DataFrame):
        self.replace_catalog(catalog)

    def replace_catalog(self, catalog: pd.DataFrame) -> None:
        index = ReplacementIndex(catalog)
        self._state = index, len(index.pairs), catalog["name"].nunique()

    @property
    def pair_count(self) -> int:
        return self._state[1]

    @property
    def name_count(self) -> int:
        return self._state[2]

    def search(self, query: str, k: int = 3) -> ReplacementResponse:
        return self._state[0].search(query, k)
