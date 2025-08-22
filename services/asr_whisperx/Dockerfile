FROM python:3.11-slim
ENV HF_HOME=/models/hf TRANSFORMERS_CACHE=/models/hf TORCH_HOME=/models/torch
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg git && rm -rf /var/lib/apt/lists/* && mkdir -p /models/hf /models/torch
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip python -m pip install -U pip && pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 9001
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","9001"]
