"""Рендер демо-скриншотов для README: терминальный стиль, реальные выводы инструментов.

Запуск:  python tools/render_demo.py   (из корня репозитория)
Результат: assets/demo_search.png, assets/demo_match.png, assets/demo_match.gif
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

FONT_DIR = "C:/Windows/Fonts"
F = ImageFont.truetype(f"{FONT_DIR}/consola.ttf", 16)
FB = ImageFont.truetype(f"{FONT_DIR}/consolab.ttf", 16)

# палитра (GitHub Dark)
BG = "#0d1117"
BAR = "#161b22"
FG = "#e6edf3"
MUTED = "#8b949e"
BLUE = "#79c0ff"
GREEN = "#3fb950"
YELLOW = "#d29922"
RED = "#f85149"

LH = 26          # высота строки
PAD = 22         # внутренние отступы
BAR_H = 36       # высота заголовка окна
WIDTH = 920      # ширина окна


class Line:
    def __init__(self, text, color=FG, font=None, indent=0):
        self.text = text
        self.color = color
        self.font = font or F
        self.indent = indent


def render(lines, title, path, reveal=None):
    """Рисует окно терминала. reveal=k — показать только первые k строк (для GIF)."""
    shown = lines if reveal is None else lines[:reveal]
    width = max(
        WIDTH,
        max((PAD * 2 + l.indent + l.font.getlength(l.text) for l in shown), default=WIDTH),
    )
    height = BAR_H + PAD * 2 + len(lines) * LH + 8
    img = Image.new("RGB", (int(width), int(height)), BG)
    d = ImageDraw.Draw(img)

    # окно
    d.rounded_rectangle([0, 0, width - 1, height - 1], radius=10, fill=BG, outline="#30363d")
    d.rectangle([0, 0, width, BAR_H], fill=BAR)
    d.rounded_rectangle([0, 0, width, BAR_H + 8], radius=10, fill=BAR)
    d.rectangle([0, BAR_H, width, BAR_H + 8], fill=BAR)
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        d.ellipse([14 + i * 20, 12, 26 + i * 20, 24], fill=c)
    tw = d.textlength(title, font=FB)
    d.text(((width - tw) / 2, 9), title, font=FB, fill=MUTED)

    y = BAR_H + PAD
    for i, l in enumerate(shown):
        x = PAD + l.indent
        if i == len(shown) - 1 and reveal is not None:
            d.text((x, y), l.text, font=l.font, fill=l.color)
            cw = l.font.getlength(l.text)
            d.rectangle([x + cw + 2, y + 2, x + cw + 10, y + 18], fill=FG)  # курсор
        else:
            d.text((x, y), l.text, font=l.font, fill=l.color)
        y += LH
    img.save(path)
    return img


SEARCH = [
    Line("› Проиндексируй demo_spec.pdf и найди «клапан 245645»", FG, FB),
    Line(""),
    Line("● index_document(path=\"demo_spec.pdf\")", BLUE),
    Line("  Проиндексировано: demo_spec.pdf — 2 страниц с текстом из 2.", GREEN),
    Line("    Кэш: demo_spec.pdf.json", MUTED),
    Line(""),
    Line("● search_spec(query=\"клапан 245645\")", BLUE),
    Line("  [95%] demo_spec.pdf, стр. 1:", YELLOW, FB),
    Line("  Спецификация вентиляционного оборудования Приточная установка", MUTED, indent=4),
    Line("  В1 1000 | 2 | шт Вентиляционная установка В-2 2000 | 1 | шт", MUTED, indent=4),
    Line("  Клапан воздушный 245645-002 | 4 | шт Воздуховод круглый 125 мм", MUTED, indent=4),
    Line("  | 350 | м Регистр воздушный РВЗ 500x250 | 6 | шт Зонт", MUTED, indent=4),
    Line("  противогрибковый 325x325 | 2 | шт Фильтр угольный ФМК-10 | 3 | шт", MUTED, indent=4),
    Line(""),
    Line("  [38%] demo_spec.pdf, стр. 2:", MUTED),
    Line("  Общие указания Монтаж вентиляции выполнять согласно СП 60.13330.2020…", MUTED, indent=4),
    Line(""),
    Line("Клапан воздушный 245645-002 — 4 шт (стр. 1). Установлен в секции", FG),
    Line("  «Спецификация вентиляционного оборудования».", FG),
]

MATCH = [
    Line("› Сверь КП поставщика со спецификацией проекта", FG, FB),
    Line(""),
    Line("● match_items(items_a=<8 позиций проекта>, items_b=<6 позиций КП>)", BLUE),
    Line(""),
    Line("Сверено позиций: 8 (эталон) / 6 (сверка). Порог: 75.0%.", FG, FB),
    Line(""),
    Line("== Совпало с расхождением количества: 1", YELLOW, FB),
    Line("  [100%] Клапан воздушный 245645-002 (4) → КП предлагает: 2", YELLOW),
    Line("== Совпало полностью: 2", GREEN, FB),
    Line("  [98%] Приточная установка В1 1000 (2)", GREEN),
    Line("  [97%] Зонт противогрибковый 325x325 (2)", GREEN),
    Line("== Нет в сверяемом перечне: 5", RED, FB),
    Line("  - Вентиляционная установка В2 2000 (1)", RED),
    Line("  - Воздуховод круглый 125 мм (350)", RED),
    Line("  - Регистр воздушный РВЗ 500x250 (6)", RED),
    Line("  - Фильтр угольный ФМК-10 (3)", RED),
    Line("  - Гибкая вставка ВГ 125 (8)", RED),
    Line("== Есть только в сверяемом перечне: 3", BLUE, FB),
    Line("  + Фильтр карманны ФК-4 (3)", BLUE),
    Line("  + Воздуховод оцинкованный 125 (350)", BLUE),
    Line("  + Камера смешения КС-800 (1)", BLUE),
]


def main():
    render(SEARCH, "Pi · ventspec-mcp — поиск по спецификации", ASSETS / "demo_search.png")
    render(MATCH, "Pi · ventspec-mcp — сверка КП с проектом", ASSETS / "demo_match.png")

    # GIF: построчное появление отчёта сверки
    frames = [render(MATCH, "Pi · ventspec-mcp — сверка КП с проектом",
                     ASSETS / f"_frame_{i:03d}.png", reveal=i)
              for i in range(2, len(MATCH) + 1)]
    frames[0].save(
        ASSETS / "demo_match.gif",
        save_all=True,
        append_images=frames[1:],
        duration=160,
        loop=0,
        optimize=True,
    )
    for f in ASSETS.glob("_frame_*.png"):
        f.unlink()
    print("Готово:", *(p.name for p in sorted(ASSETS.iterdir())), sep="\n  ")


if __name__ == "__main__":
    main()
