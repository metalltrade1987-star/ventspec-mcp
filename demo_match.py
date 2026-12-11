"""Демо сверки: спецификация проекта (из demo_spec.pdf) против перечня из КП."""
import io
import json
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import server

# Позиции из проектной спецификации (demo_spec.pdf, стр. 1)
project = [
    {"name": "Приточная установка В1 1000", "qty": "2"},
    {"name": "Вентиляционная установка В2 2000", "qty": "1"},
    {"name": "Клапан воздушный 245645-002", "qty": "4"},
    {"name": "Воздуховод круглый 125 мм", "qty": "350"},
    {"name": "Регистр воздушный РВЗ 500x250", "qty": "6"},
    {"name": "Зонт противогрибковый 325x325", "qty": "2"},
    {"name": "Фильтр угольный ФМК-10", "qty": "3"},
    {"name": "Гибкая вставка ВГ 125", "qty": "8"},
]

kp = json.loads((ROOT / "examples" / "kp_sample.json").read_text(encoding="utf-8"))["items"]

print(server.match_items(project, kp))
