FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./idm_service

ENV PYTHONPATH=/app

CMD ["python", "-m", "idm_service.app.main"]

