"""Read Finn's synthetic GPS-only tracks. No routing or place metadata at runtime."""
from functools import lru_cache
from zipfile import ZipFile


@lru_cache(maxsize=1)
def month(folder):
    with ZipFile(folder / "finn.zip") as archive:
        return tuple((name, archive.read(name)) for name in archive.namelist())
