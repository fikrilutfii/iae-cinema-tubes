FROM python:3.9-slim

WORKDIR /app

# Copy requirements and install
COPY seat-management-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY seat-management-service/ /app/seat_management_service/

# Copy shared integration layer
COPY integration-layer/ /app/integration_layer/

ENV PYTHONPATH=/app
EXPOSE 8004

CMD ["python", "seat_management_service/app.py"]
