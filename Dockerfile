FROM python:3.12-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 ask && mkdir -p /app/data && chown -R ask:ask /app
COPY --chown=ask:ask ixad /app/ixad
COPY --chown=ask:ask web /app/web
COPY --chown=ask:ask run.py manage_family.py /app/
USER ask
EXPOSE 8765
ENV IXAD_HOST=0.0.0.0 IXAD_PORT=8765 IXAD_DATA_DIR=/app/data ASK_FAMILY_MODE=true ASK_DEFAULT_PROVIDER=cloud
CMD ["python","run.py"]
