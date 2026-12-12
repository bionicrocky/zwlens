ARG BUILD_FROM
FROM ${BUILD_FROM}
RUN apk add --no-cache python3
WORKDIR /app
# app/ is filled from the zwlens repo by tools/ha-addon-sync.sh (the seewave package only)
COPY app/ /app/
COPY run.py /run.py
ENV XDG_CONFIG_HOME=/data PYTHONUNBUFFERED=1
CMD ["python3", "/run.py"]
