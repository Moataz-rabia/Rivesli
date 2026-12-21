# =============================================================================
# Fichier: pdf_storage.py
# Projet: Rivesli - Application de révision en français
# Description: Gestion du stockage des fichiers PDF dans le dossier uploads/.
# =============================================================================
import asyncio
from pathlib import Path

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"


async def ensure_dir() -> None:
    await asyncio.to_thread(UPLOAD_DIR.mkdir, parents=True, exist_ok=True)


async def save(name: str, data: bytes) -> None:
    await ensure_dir()
    await asyncio.to_thread((UPLOAD_DIR / name).write_bytes, data)


async def read(name: str) -> bytes:
    return await asyncio.to_thread((UPLOAD_DIR / name).read_bytes)


async def exists(name: str) -> bool:
    return await asyncio.to_thread((UPLOAD_DIR / name).exists)


async def delete(name: str) -> None:
    path = UPLOAD_DIR / name
    if await exists(name):
        await asyncio.to_thread(path.unlink)


async def delete_many(names: list[str]) -> None:
    for name in names:
        await delete(name)
