import requests
import time
import random

ORION = "http://localhost:1026/v2/entities/EV_001/attrs"

def false_data_attack():
    data = {
        "speed": {"value": random.randint(200, 350)},
        "batteryLevel": {"value": random.randint(120, 150)}
    }
    requests.patch(ORION, json=data)
    print("False data injected:", data)

def normal_data():
    data = {
        "speed": {"value": random.randint(40, 100)},
        "batteryLevel": {"value": random.randint(40, 90)}
    }
    requests.patch(ORION, json=data)
    print("Normal data:", data)

while True:
    normal_data()
    time.sleep(5)

    false_data_attack()
    time.sleep(10)
