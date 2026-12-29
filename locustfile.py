import uuid
import random
from locust import HttpUser, task, between

class FlashSaleBuyer(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(4)
    def normal_buy(self):
        payload = {
            "userId": f"user_{random.randint(1, 5000)}",
            "productId": "iphone-16",
            "idempotencyKey": str(uuid.uuid4())
        }
        self.client.post("/api/buy", json=payload)

    @task(1)
    def laggy_double_click(self):
        shared_key = f"retry_{random.randint(1, 50)}"
        payload = {
            "userId": "laggy_user",
            "productId": "iphone-16",
            "idempotencyKey": shared_key
        }
        self.client.post("/api/buy", json=payload)
        self.client.post("/api/buy", json=payload)
