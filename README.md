# Sales Aggregator

Мини-сервис на FastAPI для загрузки, хранения и агрегации данных о продажах с маркетплейсов.

## Реализовано

- `POST /sales` — пакетное добавление продаж
- `GET /sales` — получение списка продаж с фильтрами и пагинацией
- `GET /analytics/summary` — агрегированные метрики за период с опциональной группировкой
- `GET /analytics/summary-usd` — те же метрики, конвертированные в USD
- `GET /analytics/top-products` — топ продуктов по `revenue` / `quantity` / `profit`
- `POST /analytics/upload-csv` — загрузка CSV с валидацией и ошибками по строкам
- Хранилище данных в памяти (in-memory)
- Получение курса USD из API ЦБ РФ с кешированием на 1 час
- JSON-логирование
- Тесты (`pytest`)
- `Dockerfile` для контейнерного запуска

## Локальный запуск

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn sales_aggregator.main:app --reload
```

Swagger UI:

- `http://127.0.0.1:8000/docs`

## Запуск тестов

```bash
pytest -q
```

## Примечания по API

- `marketplace`: `ozon | wildberries | yandex_market`
- `status`: `delivered | returned | cancelled`
- Денежные метрики в summary считаются только по записям со статусом `delivered`
- `return_rate` рассчитывается как `returned / (delivered + returned) * 100`
- Если API курса валют недоступен, `/analytics/summary-usd` возвращает `503`

## Docker

```bash
docker build -t sales-aggregator .
docker run --rm -p 8000:8000 sales-aggregator
```
