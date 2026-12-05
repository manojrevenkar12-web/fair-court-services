from functools import cache

import yaml

from .paths import CONFIG


@cache
def _read(name: str) -> dict:
    return yaml.safe_load((CONFIG / name).read_text(encoding="utf-8"))


def world() -> dict:
    return _read("world.yml")


def lab() -> dict:
    return _read("lab.yml")
