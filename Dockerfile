FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
COPY templates/ ./templates/
RUN mkdir -p /app/data/requests /app/data/plans /app/logs && \
    useradd -m -u 1000 commsuser && \
    chown -R commsuser:commsuser /app
USER commsuser
CMD ["python", "-u", "src/comms_plan.py"]
