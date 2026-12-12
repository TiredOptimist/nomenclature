from pathlib import Path

import pandas as pd
from flask import Flask

from core.config_builder import format_size
from core.loader import load_catalog
from core.service import NomenclatureService

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = {
    "CATALOG_PATH": PROJECT_ROOT / "data" / "processed" / "replacements.json",
    "SOURCE_DIR": PROJECT_ROOT / "data",
    "MAX_CONTENT_LENGTH": 20 * 1024 * 1024,
}


def load_startup_catalog(catalog_path: Path, source_dir: Path) -> pd.DataFrame:
    if catalog_path.exists():
        return pd.read_json(catalog_path, orient="records")
    sources = sorted(source_dir.glob("*.xlsx"))
    if not sources:
        raise FileNotFoundError(f"Нет ни {catalog_path}, ни XLSX-справочников в {source_dir}")
    return load_catalog(sources)


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(DEFAULT_CONFIG)
    app.config.update(config or {})
    catalog = load_startup_catalog(Path(app.config["CATALOG_PATH"]), Path(app.config["SOURCE_DIR"]))
    app.extensions["nomenclature"] = NomenclatureService(catalog)
    app.add_template_filter(format_size, "size")

    from app.routes import blueprint
    app.register_blueprint(blueprint)
    return app
