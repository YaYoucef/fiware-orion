from flask import Flask, request, jsonify, Response
import time
from prometheus_client import Gauge, Counter, generate_latest

app = Flask(__name__)

# ---------------------------------------------------------
# 1. MÉTRIQUES PROMETHEUS (AVEC LABELS POUR LE TABLEAU)
# ---------------------------------------------------------
# L'ajout de ['device_id'] permet de créer une ligne par véhicule dans Grafana
ev_speed = Gauge('ev_speed_kmh', 'Vitesse temps réel par véhicule', ['device_id'])
ev_battery = Gauge('ev_battery_level', 'Niveau batterie par véhicule', ['device_id'])
ev_temperature = Gauge('ev_temperature_celsius', 'Température par véhicule', ['device_id'])

# Métriques globales pour les alertes de sécurité
anomaly_counter = Counter("anomalies_detected_total", "Total des anomalies FDI détectées")
replay_counter = Counter("replay_attacks_total", "Nombre d'attaques Replay suspectées")

# Cache pour la détection de Replay (Vérification temporelle)
last_values = {}

# ---------------------------------------------------------
# 2. LOGIQUE DE DÉTECTION D'ANOMALIES
# ---------------------------------------------------------
def analyze_vehicle_data(vehicle):
    vid = vehicle["id"]
    
    # Extraction sécurisée des données NGSI-LD envoyées par Orion
    speed = vehicle.get("speed", {}).get("value", 0)
    battery = vehicle.get("batteryLevel", {}).get("value", 0)
    temp = vehicle.get("temperature", {}).get("value", 0)

    now = time.time()

    # ---- A. Détection FDI (Seuils Physiques) ----
    is_anomaly = False
    if speed > 180 or speed < 0:
        is_anomaly = True
    if battery > 100 or battery < 0:
        is_anomaly = True
    if temp < -20 or temp > 75:
        is_anomaly = True

    if is_anomaly:
        print(f"🚨 [FDI ATTACK] Anomalie détectée sur {vid} (V:{speed}, B:{battery}%)")
        anomaly_counter.inc()

    # ---- B. Détection de Replay (Données figées) ----
    if vid in last_values:
        prev = last_values[vid]
        # Si la batterie est identique mais que le temps s'écoule (> 20s)
        if prev["battery"] == battery and (now - prev["timestamp"]) > 20:
            if speed > 5: # On ne suspecte un replay que si le véhicule est censé rouler
                print(f"⚠️ [REPLAY ATTACK] Données figées suspectées sur {vid}")
                replay_counter.inc()

    # ---- C. Mise à jour du Cache et des Jauges Prometheus ----
    last_values[vid] = {"battery": battery, "timestamp": now}
    
    # MISE À JOUR AVEC LABELS (Crucial pour le tableau "Digital Twin" de Grafana)
    ev_speed.labels(device_id=vid).set(speed)
    ev_battery.labels(device_id=vid).set(battery)
    ev_temperature.labels(device_id=vid).set(temp)

# ---------------------------------------------------------
# 3. ENDPOINT PUSH (NOTIFICATIONS ORION)
# ---------------------------------------------------------
@app.route('/v2/notify', methods=['POST'])
def receive_notification():
    notification = request.json
    if not notification or 'data' not in notification:
        return jsonify({"error": "Format invalide"}), 400

    # Orion peut envoyer plusieurs véhicules dans une seule notification
    vehicles = notification['data']
    for v in vehicles:
        analyze_vehicle_data(v)

    return jsonify({"status": "success", "received": len(vehicles)}), 200

# ---------------------------------------------------------
# 4. EXPOSITION DES MÉTRIQUES
# ---------------------------------------------------------
@app.route('/metrics')
def metrics():
    return Response(generate_latest(), mimetype="text/plain")

if __name__ == "__main__":
    print("✅ Monitoring Service démarré en mode PUSH (Port 8000)")
    print("📊 Métriques individuelles activées pour le Jumeau Numérique")
    # Lancement du serveur Flask
    app.run(host="0.0.0.0", port=8000)

