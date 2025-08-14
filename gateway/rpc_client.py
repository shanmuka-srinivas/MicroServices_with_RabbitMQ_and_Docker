import pika
import uuid
import json
import os
from urllib.parse import urlparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
RABBITMQ_URL = os.environ.get("RABBITMQ_URL")

if not RABBITMQ_URL:
    raise ValueError("RABBITMQ_URL not set in environment")

# Parse the URL
parsed_url = urlparse(RABBITMQ_URL)
credentials = pika.PlainCredentials(parsed_url.username, parsed_url.password)

class StudentRpcClient:
    def __init__(self):
        self.connection = pika.BlockingConnection(
            pika.ConnectionParameters(
                host=parsed_url.hostname,
                port=parsed_url.port,
                credentials=credentials
            )
        )
        self.channel = self.connection.channel()

        result = self.channel.queue_declare(queue='', exclusive=True)
        self.callback_queue = result.method.queue

        self.channel.basic_consume(
            queue=self.callback_queue,
            on_message_callback=self.on_response,
            auto_ack=True
        )

    def on_response(self, ch, method, props, body):  #consumer
        if self.corr_id == props.correlation_id:
            self.response = body

    def call(self, message: dict):
        self.response = None
        self.corr_id = str(uuid.uuid4())

        self.channel.basic_publish(
            exchange='',
            routing_key='student_service',
            properties=pika.BasicProperties(
                reply_to=self.callback_queue,
                correlation_id=self.corr_id,
            ),
            body=json.dumps(message)
        )
        while self.response is None:
            self.connection.process_data_events()
        return json.loads(self.response)
