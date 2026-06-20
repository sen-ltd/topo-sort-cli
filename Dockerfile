FROM python:3.12-alpine AS builder

WORKDIR /app
COPY src/ src/
COPY main.py .

RUN python -m compileall src/ main.py

FROM alpine:3.20

RUN apk add --no-cache python3 && \
    adduser -D -h /app toposort

WORKDIR /app
COPY --from=builder /app/ .

USER toposort

ENTRYPOINT ["python3", "main.py"]
