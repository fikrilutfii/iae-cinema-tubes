import os
import json
import time
import pika
from models import db, Seat
from integration_layer.adapter import MessageAdapter

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

PAYMENT_SUCCESS_SEAT_QUEUE = os.getenv("PAYMENT_SUCCESS_SEAT_QUEUE", "payment.success.seat")
ROUTER_QUEUE = os.getenv("ROUTER_QUEUE", "integration.router")
DLX_EXCHANGE = os.getenv("DLX_EXCHANGE", "dlx.exchange")

def publish_seat_booked_event(seat_data: dict):
    """Publishes the seat.booked event to the Integration Router."""
    envelope = MessageAdapter.wrap(seat_data, event_type="seat.booked", sender="seat-management-service")
    
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    connection = pika.BlockingConnection(pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials
    ))
    channel = connection.channel()
    
    channel.queue_declare(
        queue=ROUTER_QUEUE,
        durable=True,
        arguments={
            'x-dead-letter-exchange': DLX_EXCHANGE,
            'x-dead-letter-routing-key': 'dead-letter'
        }
    )
    
    channel.basic_publish(
        exchange='',
        routing_key=ROUTER_QUEUE,
        body=json.dumps(envelope),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    
    print(f"[Seat Mgmt Service] Published event seat.booked with Message ID: {envelope['header']['message_id']}")
    connection.close()

def start_consumer(app):
    """
    Listens to the payment.success.seat queue to reserve seats.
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
            print("[Seat Consumer] Connecting to RabbitMQ...")
            connection = pika.BlockingConnection(parameters)
            print("[Seat Consumer] Connected to RabbitMQ.")
            break
        except pika.exceptions.AMQPConnectionError:
            print("[Seat Consumer] RabbitMQ not ready. Retrying in 5 seconds...")
            time.sleep(5)

    channel = connection.channel()
    
    channel.queue_declare(
        queue=PAYMENT_SUCCESS_SEAT_QUEUE,
        durable=True,
        arguments={
            'x-dead-letter-exchange': DLX_EXCHANGE,
            'x-dead-letter-routing-key': 'dead-letter'
        }
    )

    def callback(ch, method, properties, body):
        with app.app_context():
            try:
                # 1. Unwrap the CDM message
                envelope = json.loads(body.decode('utf-8'))
                header, payload = MessageAdapter.unwrap(envelope)
                
                booking_id = payload.get("booking_id")
                schedule_id = payload.get("schedule_id")
                seat_number_str = payload.get("seat_number")
                correlation_id = payload.get("correlation_id")

                print(f"[Seat Consumer] Processing seat reservation for booking {booking_id} (Seats: {seat_number_str})")

                if not seat_number_str or not schedule_id:
                    raise ValueError("Missing seat_number or schedule_id in payload")

                # Parse seats (e.g. "A1, A2" -> ["A1", "A2"])
                seats_to_reserve = [s.strip() for s in str(seat_number_str).split(",") if s.strip()]

                # Find seats in DB
                db_seats = Seat.query.filter(
                    Seat.schedule_id == schedule_id,
                    Seat.seat_number.in_(seats_to_reserve)
                ).all()

                # Update seats
                for seat in db_seats:
                    seat.status = 'RESERVED'
                    seat.booking_id = booking_id
                
                db.session.commit()
                print(f"[Seat Consumer] Successfully reserved {len(db_seats)} seats for booking {booking_id}.")

                # Publish seat.booked event
                seat_payload = {
                    "booking_id": booking_id,
                    "schedule_id": schedule_id,
                    "seats": seats_to_reserve,
                    "correlation_id": correlation_id
                }
                publish_seat_booked_event(seat_payload)

                ch.basic_ack(delivery_tag=method.delivery_tag)

            except Exception as e:
                print(f"[Seat Consumer] Error reserving seats: {e}")
                db.session.rollback()
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=PAYMENT_SUCCESS_SEAT_QUEUE, on_message_callback=callback)
    print(f"[*] Seat Management Service consumer is listening on queue: {PAYMENT_SUCCESS_SEAT_QUEUE}")
    
    try:
        channel.start_consuming()
    except Exception as e:
        print(f"[Seat Consumer] Consumer thread error: {e}")
