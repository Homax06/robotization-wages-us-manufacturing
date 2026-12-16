# Reproducible environment for the robotization-wages pipeline.
# Build:  docker build -t robots-wages .
# Run:    docker run --rm -v "$(pwd)/results:/app/results" -v "$(pwd)/reports:/app/reports" robots-wages
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg

WORKDIR /app

# Dependencies first: this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.yaml pytest.ini ./
COPY src ./src
COPY tests ./tests
COPY data ./data
COPY reports ./reports

# Default: reproduce every table and figure of the paper from the raw data in data/raw.
#   docker run --rm -v "$(pwd)/reports:/app/reports" -v "$(pwd)/results:/app/results" robots-wages
CMD ["python", "-m", "src.reproduce"]
