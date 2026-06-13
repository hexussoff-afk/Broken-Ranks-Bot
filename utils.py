from pathlib import Path


def get_project_root() -> Path:
    return Path(__file__).parent


def load_json(path: str):
    from json import load
    with Path(path).open("r", encoding="utf-8") as file:
        return load(file)
