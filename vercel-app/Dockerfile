FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CRAM_REQUIRE_AUTH=true \
    PORT=8000

WORKDIR /app
COPY vercel-app/requirements.txt ./requirements.txt
COPY vercel-app/backend/requirements.txt ./backend-requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt -r backend-requirements.txt

COPY vercel-app/ ./
RUN useradd --create-home --uid 10001 cram
USER 10001:10001
EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
