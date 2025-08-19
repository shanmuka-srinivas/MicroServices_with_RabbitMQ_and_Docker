from urllib.parse import urlparse
import pika
import sys
import os
import email_service
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
RABBITMQ_URL = os.environ.get("RABBITMQ_URL")

def main():
    parsed_url = urlparse(RABBITMQ_URL)
    credentials = pika.PlainCredentials(parsed_url.username, parsed_url.password)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=parsed_url.hostname,
            port=parsed_url.port,
            credentials=credentials
        )
    )
    channel = connection.channel()
    channel.queue_declare(queue='notification_service')
    def callback(ch, method, properties, body):
        try:
            err = email_service.notification(body)
            if err:
                ch.basic_nack(delivery_tag=method.delivery_tag)
            else:
                ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            print(f"Error processing message: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag)
    channel.basic_consume(
        queue="notification_service", on_message_callback=callback, auto_ack=False
    )
    print("Waiting for messages. To exit press CTRL+C")
    channel.start_consuming()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted")
        try:
            sys.exit(0)
        except SystemExit:
            os._exit(0)