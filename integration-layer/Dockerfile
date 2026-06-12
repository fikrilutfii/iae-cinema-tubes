FROM python:3.9-slim

WORKDIR /app

# Copy the integration layer requirements and install
COPY integration-layer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all integration-layer code
COPY integration-layer/ /app/integration_layer/

# Set Python path to find integration_layer
ENV PYTHONPATH=/app

# Run the router daemon
CMD ["python", "integration_layer/router.py"]
