FROM python:3.12-slim
WORKDIR /app
COPY requirements-light.txt .
RUN pip install --no-cache-dir -r requirements-light.txt && useradd --create-home appuser
COPY energy_grid/ ./energy_grid/
COPY models/ ./models/
COPY scripts/health_check.py ./scripts/health_check.py
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["uvicorn", "energy_grid.api:app", "--host", "0.0.0.0", "--port", "8000"]
