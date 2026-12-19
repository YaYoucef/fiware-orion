import hashlib
import requests
import time
import random

from prometheus_client import start_http_server
from prometheus_client import Counter, Histogram

# Orion Context Broker
ORION = "http://orion:1026/v2/entities?type=ElectricVehicle"

# ---------------------------
# Prometheus Metrics
# ---------------------------

tx_counter = Counter(
    "blockchain_transactions_total",
    "Total blockchain transactions"
)

tx_latency = Histogram(
    "blockchain_tx_latency_seconds",
    "Blockchain transaction latency"
)

hash_time = Histogram(
    "hash_generation_seconds",
    "Hash generation time"
)

tamper_counter = Counter(
    "tampering_detected_total",
    "Number of detected tampering events"
)

# ---------------------------
# Hash Function
# ---------------------------

def compute_hash(vehicle):

    start = time.time()

    data = f"{vehicle['id']}{vehicle['speed']['value']}{vehicle['batteryLevel']['value']}"

    h = hashlib.sha256(data.encode()).hexdigest()

    hash_time.observe(time.time() - start)

    return h

# ---------------------------
# Fetch vehicles from Orion
# ---------------------------

def fetch_vehicles():

    r = requests.get(ORION)
    return r.json()

# ---------------------------
# Fake blockchain write
# (simulate latency)
# ---------------------------

def send_to_blockchain(vehicle_id, hash_value):

    start = time.time()

    # Simulate blockchain delay
    time.sleep(random.uniform(0.05, 0.2))

    tx_latency.observe(time.time() - start)

    tx_counter.inc()

# ---------------------------
# Tampering Detection
# ---------------------------

def detect_tampering(vehicle):

    if vehicle["speed"]["value"] > 200:
        tamper_counter.inc()

# ---------------------------
# Main Loop
# ---------------------------

if __name__ == "__main__":

    print("Blockchain adapter with metrics started")

    start_http_server(8011)

    while True:

        vehicles = fetch_vehicles()

        for v in vehicles:

            detect_tampering(v)

            h = compute_hash(v)

            send_to_blockchain(v["id"], h)

        time.sleep(5)
