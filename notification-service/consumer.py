import os
import json
import time
import uuid
import pika
from models import db, Notification
from transformer import TicketXMLTransformer
from integration_layer.adapter import MessageAdapter

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

PAYMENT_SUCCESS_NOTIFICATION_QUEUE = os.getenv("PAYMENT_SUCCESS_NOTIFICATION_QUEUE", "payment.success.notification")
ROUTER_QUEUE = os.getenv("ROUTER_QUEUE", "integration.router")
DLX_EXCHANGE = os.getenv("DLX_EXCHANGE", "dlx.exchange")

def publish_notification_send_event(notif_data: dict):
    """Publishes the notification.send event to the Integration Router."""
    envelope = MessageAdapter.wrap(notif_data, event_type="notification.send", sender="notification-service")
    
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
    
    print(f"[Notification Service] Published event notification.send with Message ID: {envelope['header']['message_id']}")
    connection.close()

def start_consumer(app):
    """
    Listens to payment.success.notification queue to translate, save, and send XML tickets.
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
            print("[Notification Consumer] Connecting to RabbitMQ...")
            connection = pika.BlockingConnection(parameters)
            print("[Notification Consumer] Connected to RabbitMQ.")
            break
        except pika.exceptions.AMQPConnectionError:
            print("[Notification Consumer] RabbitMQ not ready. Retrying in 5 seconds...")
            time.sleep(5)

    channel = connection.channel()
    
    channel.queue_declare(
        queue=PAYMENT_SUCCESS_NOTIFICATION_QUEUE,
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
                customer_name = payload.get("customer_name")
                correlation_id = payload.get("correlation_id")

                print(f"[Notification Consumer] Generating E-Ticket for booking {booking_id} (Customer: {customer_name})")

                # 2. Transform the JSON payload into XML format
                xml_ticket = TicketXMLTransformer.to_eticket_xml(payload)
                print(f"[Notification Consumer] XML Generated:\n{xml_ticket}")

                # 3. Save to Database
                recipient_email = f"{customer_name.lower().replace(' ', '_')}@example.com"
                notification_id = str(uuid.uuid4())
                
                notif = Notification(
                    id=notification_id,
                    booking_id=booking_id,
                    recipient_email=recipient_email,
                    message_xml=xml_ticket,
                    status="SENT"
                )
                db.session.add(notif)
                db.session.commit()
                print(f"[Notification Consumer] E-ticket saved to DB for booking {booking_id}.")

                # 4. Publish notification.send event
                notif_payload = {
                    "notification_id": notification_id,
                    "booking_id": booking_id,
                    "recipient_email": recipient_email,
                    "status": "SENT",
                    "correlation_id": correlation_id
                }
                publish_notification_send_event(notif_payload)

                ch.basic_ack(delivery_tag=method.delivery_tag)

            except Exception as e:
                print(f"[Notification Consumer] Error handling notification: {e}")
                db.session.rollback()
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=PAYMENT_SUCCESS_NOTIFICATION_QUEUE, on_message_callback=callback)
    print(f"[*] Notification Service consumer is listening on queue: {PAYMENT_SUCCESS_NOTIFICATION_QUEUE}")
    
    try:
        channel.start_consuming()
    except Exception as e:
        print(f"[Notification Consumer] Consumer thread error: {e}")
