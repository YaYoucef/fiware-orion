import requests
import time
import sys

# Configuration
ORION_URL = "http://localhost:1026/v2/subscriptions"
MONITORING_URL = "http://monitoring-service:8000/v2/notify"
BLOCKCHAIN_URL = "http://blockchain-adapter:5000/v2/notify"

def create_subscription(description, url):
    subscription_payload = {
        "description": description,
        "subject": {
            "entities": [{"idPattern": ".*", "type": "ElectricVehicle"}],
            "condition": {
                "attrs": ["speed", "batteryLevel", "temperature"]
            }
        },
        "notification": {
            "http": {"url": url},
            "attrs": ["speed", "batteryLevel", "temperature"],
            "metadata": ["dateCreated", "dateModified"]
        },
        "throttling": 1 # Minimum 1 seconde entre notifications pour ne pas saturer
    }

    try:
        response = requests.post(ORION_URL, json=subscription_payload)
        if response.status_code == 201:
            print(f"✅ Succès : {description}")
        elif response.status_code == 422:
            print(f"ℹ️ {description} : Déjà existante ou invalide.")
        else:
            print(f"❌ Erreur pour {description} : {response.status_code} - {response.text}")
    except requests.exceptions.ConnectionError:
        print("❌ Erreur : Impossible de contacter Orion. Est-il lancé ?")
        sys.exit(1)

if __name__ == "__main__":
    print("⏳ Attente de l'initialisation d'Orion...")
    time.sleep(2) # Petit délai de sécurité

    # 1. Création de l'abonnement pour le Monitoring (Alertes & Métriques)
    create_subscription("Notification vers Monitoring Service", MONITORING_URL)

    # 2. Création de l'abonnement pour la Blockchain (Ancrage & Intégrité)
    create_subscription("Notification vers Blockchain Adapter", BLOCKCHAIN_URL)

    print("\n🚀 Configuration terminée. Orion va maintenant 'pousser' les données vers vos services.")

