FROM alpine:3.22
ARG MINIO_RELEASE=RELEASE.2025-09-07T16-13-09Z
ARG MINIO_SHA256=7c5bd8512c6e966455b1d198209358b2d191c77a83ab377c4073281065fb855f
RUN apk add --no-cache ca-certificates \
    && wget -O /usr/local/bin/minio "https://github.com/minio/minio/releases/download/${MINIO_RELEASE}/minio.linux-amd64.${MINIO_RELEASE}" \
    && printf '%s  %s\n' "$MINIO_SHA256" /usr/local/bin/minio | sha256sum -c - \
    && chmod 0755 /usr/local/bin/minio \
    && addgroup -S minio \
    && adduser -S -G minio minio \
    && mkdir /data \
    && chown minio:minio /data
USER minio
ENTRYPOINT ["/usr/local/bin/minio"]
