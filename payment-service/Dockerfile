FROM python:3.9-slim

WORKDIR /app

# Copy requirements and install
COPY payment-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY payment-service/ /app/payment_service/

# Copy shared integration layer
COPY integration-layer/ /app/integration_layer/

ENV PYTHONPATH=/app
EXPOSE 8003

CMD ["python", "payment_service/app.py"]
