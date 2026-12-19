FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY data/knowledge_base/ ./data/knowledge_base/
COPY data/raw_crawled_references/ ./data/raw_crawled_references/
ENV PYTHONPATH=/app/backend
ENV SMARTLOGI_SKIP_AUTO_INSTALL=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
