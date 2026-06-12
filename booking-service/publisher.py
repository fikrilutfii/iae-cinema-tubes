import os
import json
import pika
from integration_layer.adapter import MessageAdapter

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")
ROUTER_QUEUE = os.getenv("ROUTER_QUEUE", "integration.router")
DLX_EXCHANGE = os.getenv("DLX_EXCHANGE", "dlx.exchange")

def publish_booking_created(booking_data: dict):
    """
    Wraps the booking details using the Canonical Data Model (CDM) adapter
    and publishes the event to the centralized Integration Router queue.
    """
    envelope = MessageAdapter.wrap(booking_data, event_type="booking.created", sender="booking-service")
    
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    connection = pika.BlockingConnection(pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials
    ))
    channel = connection.channel()
    
    # Ensure router queue is declared with Dead Letter Exchange argument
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
    
    print(f"[Booking Service] Published event booking.created with Message ID: {envelope['header']['message_id']}")
    connection.close()
