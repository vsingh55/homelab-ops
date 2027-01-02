FROM docker.io/library/python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir \
        pypdf \
        python-docx \
        ebooklib \
        beautifulsoup4 \
        edge-tts \
        pykakasi

WORKDIR /app
COPY app.py /app/app.py

EXPOSE 8090
CMD ["python3", "/app/app.py"]
