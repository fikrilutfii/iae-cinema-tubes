FROM python:3.9-slim

WORKDIR /app

# Copy requirements and install
COPY schedule-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY schedule-service/ /app/schedule_service/

# Copy shared integration layer
COPY integration-layer/ /app/integration_layer/

ENV PYTHONPATH=/app
EXPOSE 8001

CMD ["python", "schedule_service/app.py"]
