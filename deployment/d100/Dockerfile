FROM python:3.13-slim
WORKDIR /opt/app
COPY runtime/d100/wheels /wheels
COPY lab100/requirements-wsl.txt lab100/wheels.sha256 ./
RUN cd /wheels && sha256sum -c /opt/app/wheels.sha256 && python -m pip install --no-index --find-links=/wheels -r /opt/app/requirements-wsl.txt && python -m pip check
COPY lab100/__init__.py lab100/ops.py lab100/schema.sql lab100/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
ENTRYPOINT ["python","-m","lab100.ops"]
CMD ["worker"]
