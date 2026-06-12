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

def publish_payment_event(payment_data: dict, event_type: str):
    """
    Wraps the payment event using the Canonical Data Model (CDM) adapter
    and publishes the event to the centralized Integration Router queue.
    """
    envelope = MessageAdapter.wrap(payment_data, event_type=event_type, sender="payment-service")
    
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
    
    print(f"[Payment Service] Published event {event_type} with Message ID: {envelope['header']['message_id']}")
    connection.close()
