# 🛡️ Blockchain- and IDS-Enabled Digital Twin Architecture for Electric Vehicle Fleets


An end-to-end, containerized **Digital Twin (DT) security and observability framework** for connected **Electric Vehicle (EV)** fleets. Built around the **FIWARE Orion Context Broker (NGSI-v2)**, the system combines a real-time **Intrusion Detection System (IDS)** (physical-bounds rules, temporal replay checks, and Isolation Forest ML) with an asynchronous **Ethereum/Solidity Blockchain Adapter** (`EVTelemetryRegistry.sol`) for cryptographic state anchoring and tamper quarantine—instrumented with **Prometheus** and **Grafana**.

---

## 🏗️ System Architecture

The framework is organized into four loosely coupled microservices layers communicating asynchronously via NGSI-v2 HTTP Push webhooks (`/v2/notify`):

<img width="666" height="618" alt="image" src="https://github.com/user-attachments/assets/bd90d8d0-5e86-45dd-bee6-94310dd770dd" />


**Key Features**

• **Closed-Loop EV Physics (simulation.py)**: Simulates multi-vehicle driving (0–120 km/h), proportional battery discharge, and IEC 61851-1 Mode 3 AC charging cycles (7, 11, 22 kW within a 20%–90% SoC window), interleaved with stochastic False Data Injection (FDI) attacks.

• **Dual-Plane Intrusion Detection (monitoring-service):**

	• **FDI Bounds Check:** Flags physically impossible speed (> 180 km/h), battery (< 0% or > 100%), or thermal readings (< -20°C or > 75°C) in < 5 ms.
  
	• **Temporal Replay Check:** Detects frozen battery SoC over > 20s during active motion (speed > 5 km/h).
  
	• **Unsupervised ML (Isolation Forest):**Detects multivariate behavioral inconsistencies across speed, SoC, temperature, and charging power. 

    • **On-Chain Tamper Quarantine (EVTelemetryRegistry.sol):** Anchors compact 32-byte SHA-256 state hashes on-chain (anchorState) while keeping raw JSON payloads and GPS coordinates off-chain in MongoDB. Corrupted updates are quarantined (reportTamper) so poisoned data never overwrites verified checkpoints.

• **Real-Time Observability:** Pre-configured Grafana dashboard tracking live fleet states, attack KPIs, True Positive Rate (TPR %), blockchain throughput (TPS), commit latency (Avg & P95), and SHA-256 hashing overhead.

 **Quick Start Guide**


**Prerequisites**


• Docker & Docker Compose (v2+)
• Python 3.10+ (pip install requests numpy prometheus-client)


1. Clone the Repository & Launch Infrastructure
git clone https://github.com<your-username>/ev-digital-twin-blockchain-security.git
cd ev-digital-twin-blockchain-security
docker compose up -d --build


2. Register FIWARE Orion Push Subscriptions

Connect Orion (:1026) to both monitoring-service (:8000) and blockchain-adapter (:5000):
bash scripts/register_subscriptions.sh


3. Start the EV Fleet Simulation
python3 simulation/simulation.py



5. Access the Dashboards & Endpoints
<img width="1165" height="623" alt="image" src="https://github.com/user-attachments/assets/bd908a15-b0b3-45c0-b1d5-8305a9f8efb3" />


**Experimental Benchmarks ($N = 20$ EVs, $\Delta t = 2.0\text{ s}$)**

Evaluated across 305,232+ committed blockchain transactions:


Metric	Measured Result	Notes
IDS True Positive Rate (TPR)
	100.0%	Zero missed FDI injections (154 / 154 caught in real time)
IDS False Positive Rate (FPR)
	0.0%	Under closed-loop Driving/Charging hysteresis (20%–90% SoC)
Sustained Blockchain Throughput
	9.05 – 9.25 tx/s	Matches nominal arrival rate minus quarantined attack packets
Mean SHA-256 Hashing Time
	109 – 111 µs	< 0.09% of total commit latency
Mean Blockchain Commit Latency
	130 ms	Non-blocking asynchronous execution
P95 Blockchain Commit Latency
	239 ms	Only 11.95% of the 2,000 ms telemetry sampling period
Off-Chain Storage Compression
	90.59%	32-byte on-chain hash vs. ~340-byte NGSI-v2 JSON entity
