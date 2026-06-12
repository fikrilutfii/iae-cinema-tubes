FROM python:3.9-slim

WORKDIR /app

# Copy requirements and install
COPY notification-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY notification-service/ /app/notification_service/

# Copy shared integration layer
COPY integration-layer/ /app/integration_layer/

ENV PYTHONPATH=/app
EXPOSE 8005

CMD ["python", "notification_service/app.py"]
