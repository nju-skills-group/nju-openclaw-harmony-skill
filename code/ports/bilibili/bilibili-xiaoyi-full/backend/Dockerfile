FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home service \
    && mkdir /data && chown service:service /data
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-bridge.txt
COPY main.py bridge.py ./
COPY src ./src
ENV XIAOYI_DATA_DIR=/data
USER service
EXPOSE 8000
CMD ["uvicorn", "bridge:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
