FROM python:3.12-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      poppler-utils \
      libzbar0 \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip \
 && pip install --no-cache-dir pypdf pdf2image pyzbar Pillow