FROM python:3.12-alpine

RUN addgroup -S -g 1000 appgroup && adduser -S -u 1000 -G appgroup appuser

RUN apk add --no-cache wget

WORKDIR /app

COPY app/main.py .

RUN mkdir -p /app/logs && chown -R appuser:appgroup /app

USER appuser

EXPOSE 3000

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://localhost:3000/healthz || exit 1

CMD ["python", "main.py"]