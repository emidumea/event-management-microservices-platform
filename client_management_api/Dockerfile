FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./client_management_api

ENV PYTHONPATH=/app

CMD ["uvicorn", "client_management_api.app.main:app", "--host", "0.0.0.0", "--port", "8001"]
