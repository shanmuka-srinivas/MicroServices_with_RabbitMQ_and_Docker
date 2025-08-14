import os
from urllib.parse import urlparse
import pika
import json
from dotenv import load_dotenv
from utils import StudentService

load_dotenv()
# RABBITMQ_URL = os.environ.get("RABBITMQ_URL")
# connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_URL))

RABBITMQ_URL = os.environ.get("RABBITMQ_URL")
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
channel.queue_declare(queue='student_service')

def on_request(ch, method, props, body):
    service = StudentService()
    response = service.process_request(body)
    ch.basic_publish(
        exchange='',
        routing_key=props.reply_to,
        properties=pika.BasicProperties(correlation_id=props.correlation_id),
        body=json.dumps(response)
    )
    ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_qos(prefetch_count=1)
channel.basic_consume(queue='student_service', on_message_callback=on_request)
print(" [x] Awaiting Student Service RPC requests")
channel.start_consuming()