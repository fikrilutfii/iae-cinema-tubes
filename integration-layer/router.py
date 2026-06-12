import os
import json
import time
import pika

# Load environment variables
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

ROUTER_QUEUE = os.getenv("ROUTER_QUEUE", "integration.router")
BOOKING_CREATED_QUEUE = os.getenv("BOOKING_CREATED_QUEUE", "booking.created")
PAYMENT_PENDING_QUEUE = os.getenv("PAYMENT_PENDING_QUEUE", "payment.pending")
PAYMENT_SUCCESS_EXCHANGE = os.getenv("PAYMENT_SUCCESS_EXCHANGE", "payment.success")
PAYMENT_SUCCESS_SEAT_QUEUE = os.getenv("PAYMENT_SUCCESS_SEAT_QUEUE", "payment.success.seat")
PAYMENT_SUCCESS_NOTIFICATION_QUEUE = os.getenv("PAYMENT_SUCCESS_NOTIFICATION_QUEUE", "payment.success.notification")
SEAT_BOOKED_QUEUE = os.getenv("SEAT_BOOKED_QUEUE", "seat.booked")
NOTIFICATION_SEND_QUEUE = os.getenv("NOTIFICATION_SEND_QUEUE", "notification.send")

DLX_EXCHANGE = os.getenv("DLX_EXCHANGE", "dlx.exchange")
DLQ_QUEUE = os.getenv("DLQ_QUEUE", "dead_letter_queue")

def connect_to_rabbitmq():
    """Connects to RabbitMQ with retry logic."""
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=600,
        blocked_connection_timeout=300
    )
    
    while True:
        try:
            print("Connecting to RabbitMQ...")
            connection = pika.BlockingConnection(parameters)
            print("Connected to RabbitMQ.")
            return connection
        except pika.exceptions.AMQPConnectionError:
            print("RabbitMQ connection failed. Retrying in 5 seconds...")
            time.sleep(5)

def setup_rabbitmq(channel):
    # 1. Setup Dead Letter Exchange and Queue
    channel.exchange_declare(exchange=DLX_EXCHANGE, exchange_type='direct', durable=True)
    channel.queue_declare(queue=DLQ_QUEUE, durable=True)
    channel.queue_bind(queue=DLQ_QUEUE, exchange=DLX_EXCHANGE, routing_key='dead-letter')

    # Common arguments for other queues to enable DLQ routing on failures
    queue_args = {
        'x-dead-letter-exchange': DLX_EXCHANGE,
        'x-dead-letter-routing-key': 'dead-letter'
    }

    # 2. Declare normal queues with DLQ configuration
    channel.queue_declare(queue=ROUTER_QUEUE, durable=True, arguments=queue_args)
    channel.queue_declare(queue=BOOKING_CREATED_QUEUE, durable=True, arguments=queue_args)
    channel.queue_declare(queue=PAYMENT_PENDING_QUEUE, durable=True, arguments=queue_args)
    channel.queue_declare(queue=SEAT_BOOKED_QUEUE, durable=True, arguments=queue_args)
    channel.queue_declare(queue=NOTIFICATION_SEND_QUEUE, durable=True, arguments=queue_args)

    # 3. Setup Pub-Sub Fanout Exchange for Payment Success
    channel.exchange_declare(exchange=PAYMENT_SUCCESS_EXCHANGE, exchange_type='fanout', durable=True)
    
    # 4. Declare and bind queues for Pub-Sub
    channel.queue_declare(queue=PAYMENT_SUCCESS_SEAT_QUEUE, durable=True, arguments=queue_args)
    channel.queue_declare(queue=PAYMENT_SUCCESS_NOTIFICATION_QUEUE, durable=True, arguments=queue_args)
    channel.queue_bind(queue=PAYMENT_SUCCESS_SEAT_QUEUE, exchange=PAYMENT_SUCCESS_EXCHANGE)
    channel.queue_bind(queue=PAYMENT_SUCCESS_NOTIFICATION_QUEUE, exchange=PAYMENT_SUCCESS_EXCHANGE)

    print("RabbitMQ exchanges, queues, and bindings established.")

def callback(ch, method, properties, body):
    try:
        # Load and parse message
        message = json.loads(body.decode('utf-8'))
        header = message.get("header", {})
        event_type = header.get("event_type")
        
        print(f"[*] Received message {header.get('message_id')} with event_type: {event_type}")

        if not event_type:
            raise ValueError("Missing event_type in message header")

        # Routing logic
        if event_type == "booking.created":
            ch.basic_publish(
                exchange='',
                routing_key=BOOKING_CREATED_QUEUE,
                body=body,
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"[x] Routed to queue: {BOOKING_CREATED_QUEUE}")

        elif event_type == "payment.pending":
            ch.basic_publish(
                exchange='',
                routing_key=PAYMENT_PENDING_QUEUE,
                body=body,
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"[x] Routed to queue: {PAYMENT_PENDING_QUEUE}")

        elif event_type == "payment.success":
            ch.basic_publish(
                exchange=PAYMENT_SUCCESS_EXCHANGE,
                routing_key='',
                body=body,
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"[x] Routed to exchange: {PAYMENT_SUCCESS_EXCHANGE} (Pub-Sub Fanout)")

        elif event_type == "seat.booked":
            ch.basic_publish(
                exchange='',
                routing_key=SEAT_BOOKED_QUEUE,
                body=body,
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"[x] Routed to queue: {SEAT_BOOKED_QUEUE}")

        elif event_type == "notification.send":
            ch.basic_publish(
                exchange='',
                routing_key=NOTIFICATION_SEND_QUEUE,
                body=body,
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"[x] Routed to queue: {NOTIFICATION_SEND_QUEUE}")

        else:
            raise ValueError(f"Unknown event_type: {event_type}")

        # Acknowledge the message since routing succeeded
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"[!] Error processing message. Routing to Dead-Letter Queue: {e}")
        # Reject message, requeue=False routes it to Dead-Letter Exchange (DLX)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

def main():
    connection = connect_to_rabbitmq()
    channel = connection.channel()
    
    # Declare queues and bindings
    setup_rabbitmq(channel)
    
    # Configure prefetch limit
    channel.basic_qos(prefetch_count=1)
    
    # Consume from the central router queue
    channel.basic_consume(queue=ROUTER_QUEUE, on_message_callback=callback)
    
    print("[*] Content-Based Router is listening on queue:", ROUTER_QUEUE)
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        channel.stop_consuming()
    connection.close()

if __name__ == "__main__":
    main()
