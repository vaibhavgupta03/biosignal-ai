# Hugging Face Spaces (and universal Docker) Dockerfile for BioSignal AI Backend
FROM python:3.12-slim

# Create non-root user required by Hugging Face Spaces (UID 1000)
RUN useradd -m -u 1000 user

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/user \
    PATH="/home/user/.local/bin:$PATH" \
    MPLCONFIGDIR=/tmp/matplotlib \
    PORT=7860

COPY --chown=user:user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user:user backend ./backend
COPY --chown=user:user data/samples ./data/samples

RUN mkdir -p /app/data/samples /app/data/reports /app/data/raw_signals /tmp/matplotlib \
    && chown -R user:user /app/data /tmp/matplotlib

USER user

EXPOSE 7860

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
