FROM python:3.12-bookworm
# The official full Python image includes Git through buildpack-deps:bookworm-scm.
# Verify that prerequisite without a separate Debian package-mirror dependency.
RUN git --version
RUN groupadd -r pqmigrate && useradd -r -g pqmigrate pqmigrate
WORKDIR /app
COPY requirements.txt .
COPY worker/requirements.txt /tmp/worker-requirements.txt
RUN pip install --no-cache-dir -r requirements.txt 'pika>=1.3,<2'
COPY __init__.py .
COPY scanner scanner
COPY resolver resolver
COPY mapper mapper
COPY risk risk
COPY report report
COPY schema schema
COPY exporters exporters
COPY knowledge knowledge
COPY worker worker
RUN mkdir -p runtime/artifacts && chown -R pqmigrate:pqmigrate runtime
USER pqmigrate
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1
CMD ["python","-u","worker/service.py"]
