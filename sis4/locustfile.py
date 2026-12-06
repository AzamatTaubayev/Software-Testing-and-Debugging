"""
locustfile.py - workload model for SIS 4.

Run (headless, one load level):
    locust -f locustfile.py --host http://127.0.0.1:8000 \
           --headless --users 30 --spawn-rate 10 --run-time 60s --csv results/level_30
"""
from locust import HttpUser, between, task


class CatalogUser(HttpUser):
    # Think time: a real user pauses between actions (average 1.0 s).
    wait_time = between(0.5, 1.5)

    @task(6)
    def list_items(self):
        self.client.get("/items", name="GET /items")

    @task(3)
    def view_item(self):
        self.client.get("/items/42", name="GET /items/[id]")

    @task(1)
    def search(self):
        self.client.get("/items/search?q=test", name="GET /items/search")
