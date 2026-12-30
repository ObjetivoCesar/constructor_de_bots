FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/api/app ./app
COPY apps/widget ./widget
COPY products/activaqr/contacto-digital/knowledge ./knowledge

ENV WIDGET_DIR=/app/widget \
    KNOWLEDGE_FILE=/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-29-v5.md

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]