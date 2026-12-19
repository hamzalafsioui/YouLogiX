FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    MODEL_PATH=/app/model \
    SERVED_MODEL_NAME=qwen2.5-1.5b-ecommerce \
    LLM_DTYPE=bfloat16

RUN pip install --no-cache-dir --retries 5 --index-url https://download.pytorch.org/whl/cpu torch

COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 -r requirements.txt

COPY server.py .
COPY model ./model

EXPOSE 8001

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
