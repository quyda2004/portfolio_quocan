"""Fetch content from the public data_source repo (quyda2004/data_source).

Public repo → no auth token needed.
In-memory cache TTL 10 phút. Fetch fail → fallback về cache cũ nếu có.
"""

import asyncio
import time

import httpx

_REPO_RAW = "https://raw.githubusercontent.com/quyda2004/data_source/main"
_TTL = 600  # 10 phút
_TIMEOUT = 5

_cache: dict[str, tuple[str, float]] = {}


async def fetch_raw(path: str) -> str:
    """Fetch file từ repo data_source. Cache 10 phút.

    Return: content string. Nếu fetch fail và có cache cũ → trả cache cũ.
    Nếu fail hoàn toàn (không có cache) → trả error message rõ để LLM biết cách xử lý.
    """
    now = time.time()
    hit = _cache.get(path)
    if hit and now - hit[1] < _TTL:
        return hit[0]

    url = f"{_REPO_RAW}/{path}"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            _cache[path] = (resp.text, now)
            return resp.text
    except Exception as e:
        if hit:
            print(f"[github_fetcher] fetch fail path={path} err={e}, dùng cache cũ")
            return hit[0]
        return (
            f"[ERROR] Không fetch được `{path}` từ GitHub: {e}. "
            f"Hãy nói với user rằng thông tin tạm thời không truy cập được, "
            f"đề nghị liên hệ trực tiếp anquoc071@gmail.com."
        )


def clear_cache() -> None:
    """Xóa toàn bộ cache. Gọi khi reload thủ công / webhook GitHub push."""
    _cache.clear()


async def fetch_many(paths: list[str]) -> list[str]:
    """Fetch song song nhiều file. Trả về list theo đúng thứ tự paths."""
    return await asyncio.gather(*[fetch_raw(p) for p in paths])
