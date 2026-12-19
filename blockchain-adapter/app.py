import hashlib
import time
import random
from flask import Flask, request, jsonify
from prometheus_client import start_http_server, Counter, Histogram, generate_latest

app = Flask(__name__)

# --- Tes Métriques Prometheus Initiales ---
tx_counter = Counter("blockchain_transactions_total", "Total blockchain transactions")
tx_latency = Histogram("blockchain_tx_latency_seconds", "Blockchain transaction latency")
hash_time = Histogram("hash_generation_seconds", "Hash generation time")
tamper_counter = Counter("tampering_detected_total", "Number of detected tampering events")

# Stockage des derniers hashes pour détection
vehicle_hashes = {}

# --- Ta fonction de calcul de Hash ---
def compute_hash(vehicle):
    start = time.time()
    # Extraction propre des valeurs du format NGSI d'Orion
    speed = vehicle.get('speed', {}).get('value', 0)
    battery = vehicle.get('batteryLevel', {}).get('value', 0)
    
    data = f"{vehicle['id']}{speed}{battery}"
    h = hashlib.sha256(data.encode()).hexdigest()
    hash_time.observe(time.time() - start)
    return h

# --- Ta simulation d'envoi Blockchain ---
def send_to_blockchain(vehicle_id, hash_value):
    start = time.time()
    time.sleep(random.uniform(0.05, 0.2)) # Simulation latence
    tx_latency.observe(time.time() - start)
    tx_counter.inc()
    
    # Hash de transaction simulé
    return hashlib.sha256(f"{vehicle_id}{hash_value}{time.time()}".encode()).hexdigest()

# --- Ta détection de fraude ---
def detect_tampering(vehicle, new_hash):
    vid = vehicle["id"]
    speed = vehicle.get('speed', {}).get('value', 0)

    if vid in vehicle_hashes:
        if vehicle_hashes[vid] != new_hash:
            if speed > 200:
                print(f"⚠️ TAMPERING DETECTED for {vid}")
                tamper_counter.inc()
    
    vehicle_hashes[vid] = new_hash

# --- LE POINT D'ENTRÉE PUSH (L'ajout Flask) ---
@app.route('/v2/notify', methods=['POST'])
def receive_notification():
    notification = request.json
    if not notification or 'data' not in notification:
        return jsonify({"error": "Invalid notification"}), 400

    # Orion envoie les entités dans la liste 'data'
    for v in notification['data']:
        h = compute_hash(v)
        detect_tampering(v, h)
        tx_hash = send_to_blockchain(v["id"], h)
        print(f"[BLOCKCHAIN PUSH] Entity: {v['id']} | Hash: {h[:10]}... | Tx: {tx_hash[:10]}...")

    return jsonify({"status": "received"}), 200

# --- Endpoint pour que Prometheus vienne lire les métriques ---
@app.route('/metrics')
def metrics():
    from prometheus_client import generate_latest
    return generate_latest(), 200

if __name__ == "__main__":
    print("🚀 Blockchain Adapter (Mode PUSH) démarré sur le port 5000")
    start_http_server(8011)
    print("📊 Métriques Prometheus disponibles sur /metrics")
    # On lance le serveur Flask
    app.run(host="0.0.0.0", port=5000)

