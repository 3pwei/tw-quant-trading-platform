# Append to the reviewed public or fixture recipe, aliased as "source".
FROM source AS collect
USER 0
COPY deploy/security/runtime-poc/collect.py /collect.py
RUN --network=none rm -rf /usr/local/lib/python3.14/lib-dynload/_tkinter.*.so /usr/local/lib/python3.14/tkinter /usr/local/lib/python3.14/idlelib /usr/local/lib/python3.14/config-* /usr/local/include && python /collect.py
FROM scratch AS minimal
COPY --from=collect /rootfs/ /
COPY --from=collect /usr/local/ /usr/local/
COPY --from=source /app/ /app/
COPY --from=source /data/ /data/
COPY --from=source /run/tw-quant-execution/ /run/tw-quant-execution/
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt SSL_CERT_DIR=/etc/ssl/certs OPENSSL_CONF=/etc/ssl/openssl.cnf LD_LIBRARY_PATH=/usr/local/lib PATH=/app/.venv/bin:/usr/local/bin:/usr/bin HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 XDG_CACHE_HOME=/tmp/.cache MPLCONFIGDIR=/tmp/matplotlib NUMBA_CACHE_DIR=/tmp/numba
WORKDIR /app
USER 10001:10001
FROM minimal AS market
CMD ["uvicorn","tw_quant.live.api:create_app","--factory","--host","0.0.0.0","--port","8000"]
FROM minimal AS worker
CMD ["python","-m","tw_quant.execution_service","run"]
FROM minimal AS fixture
LABEL io.tw-quant.capability.market.shioaji="true" io.tw-quant.shioaji.version="1.8.1"
CMD ["uvicorn","staging_composition:create_app","--factory","--host","0.0.0.0","--port","8000"]
