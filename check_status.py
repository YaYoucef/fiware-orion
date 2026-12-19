import requests

ORION_SUBS = "http://localhost:1026/v2/subscriptions"

def check_health():
    try:
        response = requests.get(ORION_SUBS)
        subs = response.json()
        
        print(f"\n--- RAPPORT DE SANTÉ ( {len(subs)} abonnements ) ---")
        for s in subs:
            desc = s.get('description', 'Sans description')
            status = s.get('status')
            sent = s.get('notification', {}).get('timesSent', 0)
            last = s.get('notification', {}).get('lastNotification', 'Jamais')
            
            icon = "✅" if status == "active" else "❌"
            print(f"{icon} {desc}")
            print(f"   Status: {status} | Messages envoyés: {sent}")
            print(f"   Dernier envoi: {last}\n")
            
    except Exception as e:
        print(f"❌ Erreur de connexion : {e}")

if __name__ == "__main__":
    check_health()

