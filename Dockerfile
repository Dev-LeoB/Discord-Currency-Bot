FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 --user-group bot \
    && install -d -m 0750 -o bot -g bot /app/data \
    && install -m 0640 -o bot -g bot /dev/null /app/data/.volume-init
COPY config ./config
COPY src ./src
USER bot
CMD ["python", "-m", "src.main"]
