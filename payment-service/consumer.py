import os
import json
import time
import uuid
import pika
import requests
from models import db, Payment
from publisher import publish_payment_event
from integration_layer.adapter import MessageAdapter

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

BOOKING_CREATED_QUEUE = os.getenv("BOOKING_CREATED_QUEUE", "booking.created")
BOOKING_SERVICE_URL = os.getenv("BOOKING_SERVICE_URL", "http://booking-service:8002")
DLX_EXCHANGE = os.getenv("DLX_EXCHANGE", "dlx.exchange")

def start_consumer(app):
    """
    Starts the consumer loop to listen for booking.created events.
    Runs inside the Flask application context.
    """
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=600,
        blocked_connection_timeout=300
    )

    # Retry connection to RabbitMQ
    connection = None
    while True:
        try:
            print("[Payment Consumer] Connecting to RabbitMQ...")
            connection = pika.BlockingConnection(parameters)
            print("[Payment Consumer] Connected to RabbitMQ.")
            break
        except pika.exceptions.AMQPConnectionError:
            print("[Payment Consumer] RabbitMQ not ready. Retrying in 5 seconds...")
            time.sleep(5)

    channel = connection.channel()
    
    # Declare the queue with DLQ settings
    channel.queue_declare(
        queue=BOOKING_CREATED_QUEUE,
        durable=True,
        arguments={
            'x-dead-letter-exchange': DLX_EXCHANGE,
            'x-dead-letter-routing-key': 'dead-letter'
        }
    )

    def callback(ch, method, properties, body):
        # Push Flask app context so SQLAlchemy works in this background thread
        with app.app_context():
            try:
                # 1. Unwrap the CDM message
                envelope = json.loads(body.decode('utf-8'))
                header, payload = MessageAdapter.unwrap(envelope)
                
                booking_id = payload.get("booking_id")
                total_price = payload.get("total_price")
                correlation_id = payload.get("correlation_id")

                print(f"[Payment Consumer] Processing payment for booking {booking_id} (Correlation ID: {correlation_id})")

                # 2. Check if payment already exists (idempotency)
                existing_payment = Payment.query.filter_by(booking_id=booking_id).first()
                if existing_payment:
                    print(f"[Payment Consumer] Payment for booking {booking_id} already exists. Skipping.")
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return

                # 3. Create PENDING payment record
                payment_id = str(uuid.uuid4())
                pending_payment = Payment(
                    id=payment_id,
                    booking_id=booking_id,
                    amount=total_price,
                    status="PENDING"
                )
                db.session.add(pending_payment)
                db.session.commit()

                # Publish payment.pending event
                pending_payload = {
                    "payment_id": payment_id,
                    "booking_id": booking_id,
                    "amount": total_price,
                    "correlation_id": correlation_id
                }
                publish_payment_event(pending_payload, event_type="payment.pending")

                # 4. Simulate payment gateway processing delay
                time.sleep(2)

                # 5. Update payment record to SUCCESS
                pending_payment.status = "SUCCESS"
                db.session.commit()
                print(f"[Payment Consumer] Payment {payment_id} marked as SUCCESS.")

                # 6. Notify Booking Service via REST API to update status to PAID
                try:
                    update_url = f"{BOOKING_SERVICE_URL}/bookings/{booking_id}/status"
                    res = requests.put(update_url, json={"status": "PAID"}, timeout=5)
                    if res.status_code == 200:
                        print(f"[Payment Consumer] Booking status successfully updated to PAID via REST.")
                    else:
                        print(f"[Payment Consumer] Warning: Failed to update booking status to PAID. HTTP {res.status_code}")
                except Exception as rest_err:
                    print(f"[Payment Consumer] Warning: REST call to update booking status failed: {rest_err}")

                # 7. Publish payment.success event
                success_payload = {
                    "payment_id": payment_id,
                    "booking_id": booking_id,
                    "amount": total_price,
                    "customer_name": payload.get("customer_name"),
                    "schedule_id": payload.get("schedule_id"),
                    "seat_number": payload.get("seat_number"),
                    "movie_title": payload.get("movie_title"),
                    "showtime": payload.get("showtime"),
                    "studio": payload.get("studio"),
                    "correlation_id": correlation_id
                }
                publish_payment_event(success_payload, event_type="payment.success")

                # Acknowledge message
                ch.basic_ack(delivery_tag=method.delivery_tag)

            except Exception as e:
                print(f"[Payment Consumer] Error in consumer callback: {e}")
                db.session.rollback()
                # Reject message and send to DLQ
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=BOOKING_CREATED_QUEUE, on_message_callback=callback)
    print(f"[*] Payment Service consumer is listening on queue: {BOOKING_CREATED_QUEUE}")
    
    try:
        channel.start_consuming()
    except Exception as e:
        print(f"[Payment Consumer] Consumer thread error: {e}")
