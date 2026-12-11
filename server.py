"""
ventspec-mcp — MCP-сервер для работы с проектной документацией и спецификациями.

Даёт агенту инструменты:
  - index_document: индексация PDF (текст по страницам)
  - search_spec:    поиск по проиндексированным документам (fuzzy)
  - read_page:      прочитать страницу PDF
  - match_items:    сверка двух перечней оборудования (fuzzy matching)
  - ocr_page:       OCR страницы через локальную vision-модель (Ollama, опционально)

Запуск: python server.py  (stdio транспорт)
"""
from __future__ import annotations

import io
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from pypdf import PdfReader
from rapidfuzz import fuzz, process

INDEX_DIR = Path(__file__).parent / "index_cache"
INDEX_DIR.mkdir(exist_ok=True)

mcp = FastMCP(
    "ventspec",
    instructions=(
        "Инструменты для работы с проектной документацией и спецификациями: "
        "индексация PDF, поиск по документам, сверка перечней оборудования."
    ),
)

# ---------------------------------------------------------------- utilities

def _norm(text: str) -> str:
    """Нормализация: регистр, ё->е, сжатие пробелов, очистка мусора OCR."""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("\u00ad", "").replace("\u2011", "-").replace("\u2010", "-")
    text = text.replace("ё", "е").lower()
    text = re.sub(r"[^\w\s%°.-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _display(text: str) -> str:
    """Чистим текст для вывода агенту: неразрывные пробелы (PDF/OCR-артефакты),
    мягкие дефисы в обычные дефисы, переносы строк в пробелы."""
    text = (text or "").replace("\u00a0", " ").replace("\u00ad", "-")
    text = re.sub(r"\s*\n\s*", " ", text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def _index_path(doc_key: str) -> Path:
    return INDEX_DIR / f"{re.sub(r'[^a-z0-9_.-]', '_', doc_key.lower())}.json"


def _load_index(doc_key: str) -> dict | None:
    p = _index_path(doc_key)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def _page_text(reader: PdfReader, page_num: int) -> str:
    try:
        return reader.pages[page_num].extract_text() or ""
    except Exception:
        return ""


# ---------------------------------------------------------------- tools

@mcp.tool()
def index_document(path: str) -> str:
    """Индексирует PDF-документ: извлекает текст по страницам и кэширует.

    Args:
        path: путь к PDF-файлу (абсолютный или относительно каталога сервера).
    """
    p = Path(path)
    if not p.exists():
        return f"ОШИБКА: файл не найден: {path}"

    reader = PdfReader(str(p))
    pages = []
    for i, page in enumerate(reader.pages):
        text = _page_text(reader, i)
        if text.strip():
            pages.append({"page": i + 1, "text": text.strip()})

    idx = {
        "source": str(p.resolve()),
        "pages_total": len(reader.pages),
        "pages_with_text": len(pages),
        "pages": pages,
    }
    _index_path(p.name).write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return (
        f"Проиндексировано: {p.name} — {idx['pages_with_text']} страниц с текстом "
        f"из {idx['pages_total']}. Кэш: {_index_path(p.name).name}"
    )


@mcp.tool()
def search_spec(query: str, doc: str = "", limit: int = 5) -> str:
    """Поиск по проиндексированным документам (fuzzy: учитывает OCR-ошибки).

    Args:
        query: поисковый запрос, например «приточная установка В1» или артикул.
        doc: необязательное имя файла документа из индекса (поиск везде, если пусто).
        limit: максимум результатов.
    """
    query_n = _norm(query)
    if not query_n:
        return "ОШИБКА: пустой запрос"

    candidates = []
    files = [Path(doc)] if doc else sorted(INDEX_DIR.glob("*.json"))
    for f in files:
        if not f.exists():
            return f"ОШИБКА: документ не проиндексирован: {f.stem}. Сначала вызови index_document."
        idx = json.loads(f.read_text(encoding="utf-8"))
        for pg in idx["pages"]:
            text_n = _norm(pg["text"])
            score = max(
                fuzz.token_sort_ratio(query_n, text_n),
                fuzz.partial_ratio(query_n, text_n[:5000]),
            )
            # бонус: точное вхождение подстроки ИЛИ все токены запроса найдены на странице
            if query_n in text_n or all(tok in text_n for tok in query_n.split()):
                score = max(score, 95.0)
            candidates.append((score, idx["source"], pg["page"], pg["text"]))

    candidates.sort(key=lambda x: -x[0])
    out = []
    for score, source, page, text in candidates[:limit]:
        snippet = _display(text)[:400]
        out.append(f"[{score:.0f}%] {Path(source).name}, стр. {page}: {snippet}")
    if not out:
        return "Ничего не найдено."
    return "\n\n".join(out)


@mcp.tool()
def read_page(path: str, page: int) -> str:
    """Читает одну страницу PDF целиком (нумерация с 1).

    Args:
        path: путь к PDF-файлу.
        page: номер страницы.
    """
    p = Path(path)
    if not p.exists():
        return f"ОШИБКА: файл не найден: {path}"
    reader = PdfReader(str(p))
    if not (1 <= page <= len(reader.pages)):
        return f"ОШИБКА: в документе {len(reader.pages)} страниц, запрошена {page}."
    text = _page_text(reader, page - 1)
    return _display(text)[:8000] if text.strip() else "На странице нет извлекаемого текста (вероятно, скан — используй ocr_page)."


@mcp.tool()
def match_items(items_a: list[dict], items_b: list[dict], threshold: float = 75.0) -> str:
    """Сверяет два перечня оборудования (например, из КП и из проекта).

    Args:
        items_a: эталонный перечень, [{"name": ..., "qty": ...}, ...].
        items_b: сверяемый перечень в том же формате.
        threshold: минимальный % совпадения для считать позицию «найденной».
    """
    def norm_item(it: dict) -> dict:
        name = _norm(str(it.get("name", "")))
        qty = str(it.get("qty", "")).strip()
        return {"name": name, "qty": qty, "raw": it}

    def fmt(it: dict) -> str:
        """Человекочитаемый вид позиции: «Клапан воздушный 245645-002 (4)»."""
        name = str(it.get("name", "")).strip()
        qty = str(it.get("qty", "")).strip()
        return f"{name} ({qty})" if qty else name

    a = [norm_item(x) for x in items_a]
    b = [norm_item(x) for x in items_b]
    b_names = [x["name"] for x in b]

    matched, unmatched = [], []
    used = set()
    for ia in a:
        if not ia["name"]:
            continue
        result = process.extractOne(ia["name"], b_names, scorer=fuzz.token_sort_ratio)
        if result and result[1] >= threshold:
            name, score, j = result
            ib = b[j]
            used.add(j)
            qty_ok = ia["qty"] == ib["qty"] or not ia["qty"] or not ib["qty"]
            matched.append({
                "score": round(score),
                "project": ia["raw"],
                "kp": ib["raw"],
                "qty_match": qty_ok,
            })
        else:
            unmatched.append(ia["raw"])

    extra = [b[j]["raw"] for j in range(len(b)) if j not in used]
    lines = [f"Сверено позиций: {len(a)} (эталон) / {len(b)} (сверка). Порог: {threshold}%.", ""]
    ok = [m for m in matched if m["qty_match"]]
    bad = [m for m in matched if not m["qty_match"]]
    lines.append(f"== Совпало с расхождением количества: {len(bad)}")
    for m in bad:
        lines.append(
            f"  [{m['score']}%] {fmt(m['project'])} → КП предлагает: "
            f"{m['kp'].get('qty', '?')}"
        )
    lines.append(f"== Совпало полностью: {len(ok)}")
    for m in sorted(ok, key=lambda x: -x["score"]):
        lines.append(f"  [{m['score']}%] {fmt(m['project'])}")
    lines.append(f"== Нет в сверяемом перечне: {len(unmatched)}")
    for u in unmatched:
        lines.append(f"  - {fmt(u)}")
    lines.append(f"== Есть только в сверяемом перечне: {len(extra)}")
    for e in extra:
        lines.append(f"  + {fmt(e)}")
    return "\n".join(lines)


@mcp.tool()
def ocr_page(path: str, page: int, ollama_url: str = "http://localhost:11434", model: str = "qwen2.5vl:7b") -> str:
    """OCR страницы PDF (для сканов) через локальную vision-модель в Ollama.

    Args:
        path: путь к PDF-файлу.
        page: номер страницы (с 1).
        ollama_url: адрес сервера Ollama.
        model: имя vision-модели.
    """
    import base64
    import requests

    p = Path(path)
    if not p.exists():
        return f"ОШИБКА: файл не найден: {path}"
    try:
        from pdf2image import convert_from_path
        images = convert_from_path(str(p), first_page=page, last_page=page, dpi=200)
        buf = io.BytesIO()
        images[0].save(buf, format="PNG")
        img_b64 = base64.b64encode(buf.getvalue()).decode()
    except Exception as e:
        return f"ОШИБКА рендера страницы: {e} (нужен poppler-utils)"

    prompt = (
        "Извлеки все таблицы и текст со страницы спецификации в JSON-массив: "
        '[{"name": "...", "qty": "...", "unit": "..."}]. Только JSON.'
    )
    try:
        r = requests.post(
            f"{ollama_url}/api/generate",
            json={"model": model, "prompt": prompt, "images": [img_b64], "stream": False},
            timeout=300,
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()[:8000]
    except Exception as e:
        return f"ОШИБКА OCR (Ollama {ollama_url}): {e}"


def main():
    mcp.run()


if __name__ == "__main__":
    main()