FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY app ./app
COPY demo ./demo
COPY evaluation ./evaluation
RUN pip install --no-cache-dir . && useradd --create-home appuser && mkdir -p /home/appuser/.docuguia && chown -R appuser:appuser /app /home/appuser/.docuguia
USER appuser
EXPOSE 8765
ENV DOCUGUIA_HOME=/home/appuser/.docuguia
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/healthz', timeout=4)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8765", "--no-access-log"]
