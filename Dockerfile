FROM python:3.11-slim

LABEL description="UTF-8 Text File Converter"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

RUN apt-get update && \
    rm -rf /var/lib/apt/lists/* && \
    apt-get clean

COPY text_converter.py .

RUN mkdir -p /app/input /app/output && \
    chown -R appuser:appuser /app

USER appuser

CMD ["python", "text_converter.py"]
