FROM python:3.9-slim

WORKDIR /app

# Copy requirements and install
COPY booking-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY booking-service/ /app/booking_service/

# Copy shared integration layer (used for importing the adapter)
COPY integration-layer/ /app/integration_layer/

ENV PYTHONPATH=/app
EXPOSE 8002

CMD ["python", "booking_service/app.py"]
