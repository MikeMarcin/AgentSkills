# Built on the host it runs on and never pushed. See deploy/README.md.
FROM python:3.11.18-slim-trixie@sha256:ffe4b0c76963e64f05484d74dbb3f67fad1effcf3c5c22c2235f0fafc8a9c98f
RUN useradd --system --uid 10001 --home-dir /nonexistent --shell /usr/sbin/nologin board \
    && install -d -o board -g board -m 0700 /data /backups
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY board_service ./board_service
USER board
VOLUME ["/data", "/backups"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"]
ENTRYPOINT ["python", "-m", "board_service", "--data", "/data"]
CMD ["serve", "--port", "8080", "--backups", "/backups"]
