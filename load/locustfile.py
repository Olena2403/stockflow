"""Навантажувальні тести NFR-01 і NFR-02.

Запуск (система піднята в Docker Compose з демо-даними):
    pip install locust
    locust -f load/locustfile.py --host http://localhost --users 100 --spawn-rate 10 --run-time 5m --headless

NFR-01 – Viewer: перегляд залишків і звітів, критерій p95 ≤ 500 мс, помилок < 1 %.
NFR-02 – Storekeeper: паралельні надходження і списання одного товару; 409 – очікувана відповідь
         при нестачі, залишок після тесту не може бути від'ємним.
"""
import random
from uuid import uuid4

from locust import HttpUser, between, task

PASSWORD = "password123"


def login(client, email: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}, name="/auth/login")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


class Viewer(HttpUser):
    weight = 8
    wait_time = between(1, 3)

    def on_start(self):
        self.h = login(self.client, "manager@test.ua")

    @task(4)
    def stock(self):
        self.client.get("/api/v1/stock", headers=self.h, name="/stock")

    @task(2)
    def summary(self):
        self.client.get("/api/v1/reports/summary", headers=self.h, name="/reports/summary")

    @task(1)
    def operations(self):
        self.client.get("/api/v1/operations", headers=self.h, name="/operations")


class Storekeeper(HttpUser):
    weight = 2
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.h = login(self.client, "keeper@test.ua")
        me = self.client.get("/api/v1/auth/me", headers=self.h).json()
        self.warehouse = me["warehouse_ids"][0]
        products = self.client.get("/api/v1/products", headers=self.h).json()
        self.product = next(p["id"] for p in products if p["unit"] == "pcs")

    def _op(self, kind: str, quantity: int):
        body = {"type": kind, "warehouse_id": self.warehouse, "reason": "Навантажувальний тест",
                "lines": [{"product_id": self.product, "quantity": quantity}]}
        headers = self.h | {"Idempotency-Key": str(uuid4())}
        with self.client.post("/api/v1/operations", json=body, headers=headers, name=f"/operations {kind}",
                              catch_response=True) as r:
            if r.status_code in (200, 201, 409):
                r.success()

    @task(1)
    def receipt(self):
        self._op("RECEIPT", random.randint(1, 5))

    @task(2)
    def write_off(self):
        self._op("WRITE_OFF", 1)
