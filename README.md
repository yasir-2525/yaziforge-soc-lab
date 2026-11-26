# 🦊 YAZIFORGE SOC LAB

A custom real-time **Security Operations Center (SOC)** home-lab dashboard and hardware monitor built with **Splunk Enterprise**, **FastAPI**, **Chart.js**, and an **ESP32 + 0.96" OLED** display.

---

## 📸 Screenshots

### Cyber Glassmorphism Web Dashboard
![Dashboard Overview](pictures/dashboard.jpg)

### Top Attacker IPs
![Top Attacker IPs](pictures/top-ips.png)

### Live Security Events (Root Privilege & Auth Telemetry)
![Root Privilege Events](pictures/root-events.png)
![Auth & SSH Events](pictures/auth-events.png)

### ESP32 Pocket SOC Monitor (Normal & Critical Alert Mode)
![ESP32 Hardware Setup](pictures/esp32-setup.jpeg)
![ESP32 Normal Mode](pictures/esp32-normal.jpeg)
![ESP32 Critical Alert](pictures/esp32-alert.jpeg)
![ESP32 Alert Blink](pictures/esp32-blink.jpeg)

---

## 🏗️ Architecture

```text
[ Windows 10 & Debian Endpoints ]
               │
               ▼ (Universal Forwarder)
      [ Splunk Enterprise ]
               │
               ▼ (REST API / SPL)
     [ FastAPI Backend (Python) ]
          │                │
          ▼                ▼
[ Web SOC Dashboard ]  [ ESP32 + OLED ]
```

---

## ✨ Key Features

* **Real-Time Telemetry:** Tracks Windows 10 (`EventCode 4624/4625`) and Debian (`/var/log/auth.log`) authentication successes and failures.
* **Critical Threat Detection:**
  * Brute-Force Attack detection with **Top Attacker IP** tracking.
  * Linux Root Privilege escalation (`sudo` / `root` session opened, filtering out `CRON` noise).
  * Windows Admin Privilege execution (`Sysmon EventCode 1` High Integrity / `EventCode 4688`).
  * Windows OpenSSH connection monitoring.
* **Interactive Alerting & Triage:**
  * Blinking red critical alert banner with **Web Audio API beep sound**.
  * One-click **`✓ ACKNOWLEDGE & CLEAR`** button that resets alerts across both the **Web Dashboard** and **ESP32**.
  * Optional **Telegram Bot** instant notifications.
* **Modern SOC UI:** Cyber Glassmorphism dark theme, Chart.js analytics, real-time system clock, and a fixed-height scrollable raw log viewer.
* **Hardware Monitor (ESP32):** Displays live Windows, Linux, and Total auth counts on a 0.96" I2C OLED, with screen inversion and LED/Buzzer alerts during critical threats.

---

## 🛠️ Tech Stack

* **SIEM:** Splunk Enterprise & Splunk Universal Forwarder
* **Backend:** Python, FastAPI, Uvicorn, Requests
* **Frontend:** HTML5, CSS3 (Glassmorphism), JavaScript, Chart.js
* **Hardware:** ESP32 Dev Module, 0.96" SSD1306 I2C OLED, ArduinoJson, Adafruit GFX/SSD1306

---

## 🔌 ESP32 Wiring Diagram

| 0.96" OLED Pin | ESP32 Pin |
| :--- | :--- |
| **VCC** | `3V3` |
| **GND** | `GND` |
| **SCL** | `GPIO 22` |
| **SDA** | `GPIO 21` |
| **Alert LED/Buzzer (+)** *(Optional)* | `GPIO 2` |

---

## 🚀 Setup & Installation

### 1. Backend Setup
```bash
cd backend
pip install fastapi uvicorn requests
```

Configure your Splunk credentials in `backend/main.py`:
```python
SPLUNK_HOST = "[https://127.0.0.1:8089](https://127.0.0.1:8089)"
SPLUNK_TOKEN = "YOUR_SPLUNK_TOKEN_HERE"
TIME_WINDOW = "-10m"
```

Run the server:
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 5000
```
Open `http://localhost:5000` in your browser.

### 2. ESP32 Setup
1. Open `esp32_monitor/esp32_monitor.ino` in **Arduino IDE**.
2. Install required libraries: `ArduinoJson`, `Adafruit SSD1306`, and `Adafruit GFX Library`.
3. Update `ssid`, `password`, and `serverUrl` (`http://<YOUR_PC_IP>:5000/api/soc-data`).
4. Upload the sketch to your ESP32.

---

## 👨‍💻 Author
Built by **Muhammed Yasir** (`@yaziforge`) — *Progress over perfection.*