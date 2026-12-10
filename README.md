# ventspec-mcp — MCP-сервер для проектной документации и спецификаций

MCP-сервер, который даёт ИИ-агентам (Claude, Pi, любой MCP-клиент) инструменты работы
с технической документацией: PDF-спецификации, перечни оборудования, сверка КП с проектом.

## Инструменты

| Инструмент | Что делает |
|---|---|
| `index_document` | индексирует PDF: текст по страницам с кэшированием |
| `search_spec` | fuzzy-поиск по проиндексированным документам (устойчив к OCR-ошибкам) |
| `read_page` | читает страницу PDF целиком |
| `match_items` | **сверка двух перечней оборудования** с fuzzy matching и отчётом о расхождениях |
| `ocr_page` | OCR скан-страниц через локальную vision-модель (Ollama + Qwen2.5-VL) |

## Подключение

### Pi
```bash
pi mcp add ventspec -- python <путь>/ventspec-mcp/server.py
```

### Любой MCP-клиент (mcp.json)
```json
{
  "mcpServers": {
    "ventspec": {
      "command": "python",
      "args": ["D:/ventspec-mcp/server.py"]
    }
  }
}
```

### Claude Desktop / Cursor
Тот же формат `mcp.json`: `command` + `args`.

## Пример использования (агентом)

> «Проиндексируй project_spec.pdf и найди, где упоминается приточная установка В1»

Агент вызовёт `index_document` → `search_spec("приточная установка В1")` → получит
номера страниц и фрагменты текста.

> «Сверь это КП с проектной спецификацией»

Агент извлечёт перечни → `match_items(эталон, КП)` → получит отчёт:
сколько позиций совпало, где расходятся количества, что отсутствует.

## Установка зависимостей

```bash
pip install mcp pypdf rapidfuzz
# опционально, для ocr_page:
pip install pdf2image requests  # + poppler-utils и Ollama c qwen2.5vl:7b
```

## Стек

Python 3.10+, [mcp](https://github.com/modelcontextprotocol/python-sdk) (FastMCP),
pypdf, rapidfuzz. Работает полностью локально — документы не покидают машину.