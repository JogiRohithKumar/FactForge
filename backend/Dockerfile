FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libseccomp2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m nltk.downloader punkt

RUN groupadd --gid 10001 factforge && useradd --no-log-init --uid 10001 --gid 10001 --create-home factforge \
    && mkdir -p /usr/local/share/nltk_data && cp -a /root/nltk_data/. /usr/local/share/nltk_data/ \
    && chmod -R a+rX /usr/local/share/nltk_data && chown factforge:factforge /app
COPY . .
ENV NLTK_DATA=/usr/local/share/nltk_data
USER factforge

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
