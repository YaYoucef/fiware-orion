import requests
import time
import random
import numpy as np
from prometheus_client import start_http_server, Gauge, Counter

# -----------------------------
# Configuration
# -----------------------------

ORION_URL = "http://localhost:1026/v2/entities"
HEADERS = {"Content-Type": "application/json"}

NUM_DEVICES = 30        # change between 10–50
UPDATE_INTERVAL = 2     # seconds

# -----------------------------
# Prometheus Metrics
# -----------------------------

battery_metric = Gauge(
    "ev_battery_level",
    "EV Battery Level (%)",
    ["vehicle"]
)

speed_metric = Gauge(
    "ev_speed_kmh",
    "EV Speed (km/h)",
    ["vehicle"]
)

charging_metric = Gauge(
    "ev_charging_power_kw",
    "EV Charging Power (kW)",
    ["vehicle"]
)

road_temp_metric = Gauge(
    "road_temperature_celsius",
    "Road Temperature (°C)"
)


injected_attacks_metric = Counter(
    "injected_attacks_total",
    "Total FDI attacks injected by simulator"
)

# -----------------------------
# Device State Storage
# -----------------------------

devices = {}

# -----------------------------
# Create or Reset Digital Twin in Orion
# -----------------------------

def create_vehicle(device_id):

    battery = random.randint(40, 100)

    entity = {
        "id": device_id,
        "type": "ElectricVehicle",
        "batteryLevel": {"type": "Number", "value": battery},
        "speed": {"type": "Number", "value": 0},
        "chargingPower": {"type": "Number", "value": 0},
        "temperature": {"type": "Number", "value": random.randint(20, 30)},
        "location": {
            "type": "geo:point",
            "value": "36.5000,2.4000"
        }
    }

    r = requests.post(ORION_URL, json=entity, headers=HEADERS)
    # If entity already exists in Orion from a previous run, reset its attributes
    if r.status_code == 422:
        attrs = {k: v for k, v in entity.items() if k not in ("id", "type")}
        requests.patch(f"{ORION_URL}/{device_id}/attrs", json=attrs, headers=HEADERS)

    devices[device_id] = {
        "battery": float(battery),
        "speed": 0,
        "is_charging": False,
        "charger_kw": 0,
        "lat": 36.5000 + random.uniform(-0.01, 0.01),
        "lon": 2.4000 + random.uniform(-0.01, 0.01)
    }

# -----------------------------
# Update Vehicle Telemetry
# -----------------------------

def update_vehicle(device_id):

    device = devices[device_id]

    # 1. Switch to CHARGING mode when battery <= 20%
    if not device["is_charging"] and device["battery"] <= 20.0:
        device["is_charging"] = True
        device["speed"] = 0
        device["charger_kw"] = random.choice([7, 11, 22])

    # 2. Switch back to DRIVING mode when battery >= 90%
    elif device["is_charging"] and device["battery"] >= 90.0:
        device["is_charging"] = False
        device["charger_kw"] = 0

    # 3. Apply Driving vs. Charging Physics
    if device["is_charging"]:
        device["speed"] = 0
        charging_power = device["charger_kw"]
        device["battery"] += charging_power * 0.08
        device["battery"] = min(100.0, device["battery"])
    else:
        charging_power = 0
        device["speed"] += random.randint(-10, 10)
        device["speed"] = max(0, min(120, device["speed"]))

        # battery consumption while driving
        device["battery"] -= device["speed"] * 0.005
        device["battery"] = max(0.0, device["battery"])

        # movement while driving
        device["lat"] += np.random.normal(0, 0.0005)
        device["lon"] += np.random.normal(0, 0.0005)

    # road temperature
    road_temp = random.randint(20, 40)

    # -----------------------------
    # Update Prometheus Metrics
    # -----------------------------

    battery_metric.labels(vehicle=device_id).set(round(device["battery"], 2))
    speed_metric.labels(vehicle=device_id).set(device["speed"])
    charging_metric.labels(vehicle=device_id).set(charging_power)
    road_temp_metric.set(road_temp)

    # -----------------------------
    # Send Update to Orion
    # -----------------------------

    data = {
        "batteryLevel": {"value": round(device["battery"], 2), "type": "Number"},
        "speed": {"value": device["speed"], "type": "Number"},
        "chargingPower": {"value": charging_power, "type": "Number"},
        "temperature": {"value": road_temp, "type": "Number"},
        "location": {
            "type": "geo:point",
            "value": f"{device['lat']},{device['lon']}"
        }
    }

    url = f"{ORION_URL}/{device_id}/attrs"

    requests.patch(url, json=data, headers=HEADERS)

    mode = f"CHARGING ({charging_power}kW)" if device["is_charging"] else f"DRIVING ({device['speed']} km/h)"
    print(f"{device_id} | {mode} | battery={device['battery']:.2f}%")

# -----------------------------
# Optional Attack Simulation
# -----------------------------

def malicious_attack(device_id):

    url = f"{ORION_URL}/{device_id}/attrs"

    fake_data = {
        "batteryLevel": {"value": 999, "type": "Number"},
        "temperature": {"value": -200, "type": "Number"},
        "speed": {"value": 250, "type": "Number"}
    }

    requests.patch(url, json=fake_data, headers=HEADERS)
    injected_attacks_metric.inc()
    print(f"⚠️ Malicious data injected from {device_id}")


# -----------------------------
# Main Simulation
# -----------------------------

print("Starting EV IoT Simulation...")

# start Prometheus exporter
start_http_server(8010)

# create fleet
for i in range(NUM_DEVICES):

    device_id = f"EV{i:03d}"

    create_vehicle(device_id)

print(f"Fleet created: {NUM_DEVICES} vehicles")

while True:

    for device_id in devices:

        # 2% probability attack
        if random.random() < 0.02:
            malicious_attack(device_id)
        else:
            update_vehicle(device_id)
             
    time.sleep(UPDATE_INTERVAL)
