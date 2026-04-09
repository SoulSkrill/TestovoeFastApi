FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sales_aggregator ./sales_aggregator

EXPOSE 8000

CMD ["uvicorn", "sales_aggregator.main:app", "--host", "0.0.0.0", "--port", "8000"]

