from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pathlib import Path
import requests
import urllib3
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = FastAPI()

# --- 1. നിന്റെ Splunk സെറ്റിംഗ്സ് ---
SPLUNK_HOST = "https://127.0.0.1:8089"
SPLUNK_TOKEN = "TYPE YOUR SPLUNK TOKEN HERE"
TIME_WINDOW = "-24h"
# --- 2. Optional: Telegram Instant Alert ---
TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID = ""
LAST_TG_ALERT_TIME = 0

BASE_DIR = Path(__file__).resolve().parent

# Alert Acknowledge സ്റ്റേറ്റ് ട്രാക്ക് ചെയ്യാൻ
ack_state = {
    "total_fail": -1,
    "latest_root_time": "",
    "latest_win_admin_time": ""
}
current_state = {
    "total_fail": 0,
    "latest_root_time": "",
    "latest_win_admin_time": ""
}


def send_telegram_alert(message: str):
    global LAST_TG_ALERT_TIME
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    now = time.time()
    if now - LAST_TG_ALERT_TIME < 60:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": f"🚨 YAZIFORGE SOC ALERT\n\n{message}"},
            timeout=5
        )
        LAST_TG_ALERT_TIME = now
    except Exception as e:
        print(f"Telegram Error: {e}")


def run_spl(query: str):
    url = f"{SPLUNK_HOST}/services/search/jobs"
    headers = {"Authorization": f"Bearer {SPLUNK_TOKEN}"}
    data = {
        "search": f"search earliest={TIME_WINDOW} {query}",
        "exec_mode": "oneshot",
        "output_mode": "json"
    }
    try:
        res = requests.post(url, headers=headers, data=data, verify=False, timeout=10)
        if res.status_code == 200:
            return res.json().get("results", [])
    except Exception as e:
        print(f"Splunk Error: {e}")
    return []


@app.post("/api/acknowledge")
def acknowledge_alert():
    ack_state["total_fail"] = current_state["total_fail"]
    ack_state["latest_root_time"] = current_state["latest_root_time"]
    ack_state["latest_win_admin_time"] = current_state["latest_win_admin_time"]
    return {"status": "acknowledged"}


@app.get("/api/soc-data")
def get_soc_data():
    # 1. Authentication Counts
    win_fail = len(run_spl('EventCode=4625'))
    win_ok   = len(run_spl('EventCode=4624 Logon_Type IN (2, 10)'))
    lin_fail = len(run_spl('("Failed password" OR "authentication failure")'))
    lin_ok   = len(run_spl('("Accepted password" OR "Accepted publickey")'))
    total_fail = win_fail + lin_fail

    # 2. Top Attacker IPs
    ip_query = (
        '(EventCode=4625 OR "Failed password") '
        '| rex field=_raw "(?<src_ip>\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b)" '
        '| stats count by src_ip | sort -count | head 5'
    )
    top_ips_raw = run_spl(ip_query)
    top_ips = [
        {"ip": r.get("src_ip"), "count": int(r.get("count", 0))}
        for r in top_ips_raw if r.get("src_ip")
    ]

    # 3. Live Alerts & Critical Threat Detection
    alerts = []
    critical_alert = False
    critical_reason = ""

    # Brute-Force Check
    for item in top_ips:
        if item["count"] >= 5 and total_fail > ack_state["total_fail"]:
            critical_alert = True
            critical_reason = f"BRUTE FORCE FROM {item['ip']} ({item['count']} fails)"
            break

    # Linux Root Privilege Accessed (CRON ഒഴിവാക്കി)
    root_events = run_spl('("session opened for user root" OR "sudo:") NOT "CRON" | head 5 | table _time, host, _raw')
    latest_root_time = root_events[0].get("_time", "") if root_events else ""

    if latest_root_time and latest_root_time != ack_state["latest_root_time"]:
        critical_alert = True
        if not critical_reason:
            critical_reason = "LINUX ROOT PRIVILEGE ACCESSED"

    for ev in root_events:
        alerts.append({
            "time": ev.get("_time", "")[:19].replace("T", " "),
            "device": ev.get("host", "debian-vmlab"),
            "type": "ROOT PRIVILEGE ACCESSED",
            "level": "CRITICAL",
            "detail": ev.get("_raw", "")
        })

    # Windows Admin Privilege Process Opened (Sysmon High Integrity അല്ലെങ്കിൽ Win 4688 Elevated)
    win_admin_events = run_spl(
        'host!="debian-vmlab" ((EventCode=1 IntegrityLevel="High") OR (EventCode=4688 (Token_Elevation_Type="%%1937" OR "Token Elevation Type: %%1937"))) '
        '| head 5 | table _time, host, _raw'
    )
    latest_win_admin_time = win_admin_events[0].get("_time", "") if win_admin_events else ""

    if latest_win_admin_time and latest_win_admin_time != ack_state["latest_win_admin_time"]:
        critical_alert = True
        if not critical_reason:
            critical_reason = "WINDOWS ADMIN PRIVILEGE OPENED"

    for ev in win_admin_events:
        alerts.append({
            "time": ev.get("_time", "")[:19].replace("T", " "),
            "device": ev.get("host", "Win10"),
            "type": "WIN ADMIN PRIVILEGE",
            "level": "CRITICAL",
            "detail": ev.get("_raw", "")
        })

    # ഇപ്പോഴത്തെ സ്റ്റേറ്റ് അപ്ഡേറ്റ് ചെയ്യുന്നു
    current_state["total_fail"] = total_fail
    current_state["latest_root_time"] = latest_root_time
    current_state["latest_win_admin_time"] = latest_win_admin_time

    # Windows SSH Connection Started (4625 ഒഴിവാക്കി)
    win_ssh = run_spl(
        'host!="debian-vmlab" EventCode!=4625 (LogName="OpenSSH/Operational" OR (EventCode=4624 (sshd OR "OpenSSH"))) '
        '| head 5 | table _time, host, _raw'
    )
    for ev in win_ssh:
        alerts.append({
            "time": ev.get("_time", "")[:19].replace("T", " "),
            "device": ev.get("host", "Win10"),
            "type": "WIN SSH CONNECTION STARTED",
            "level": "WARNING",
            "detail": ev.get("_raw", "")
        })

    # Recent Auth Failures (Win + Linux)
    fail_events = run_spl('(EventCode=4625 OR "Failed password") | head 5 | table _time, host, _raw')
    for ev in fail_events:
        alerts.append({
            "time": ev.get("_time", "")[:19].replace("T", " "),
            "device": ev.get("host", "Endpoint"),
            "type": "AUTH FAILURE",
            "level": "ALERT",
            "detail": ev.get("_raw", "")
        })

    if critical_alert:
        send_telegram_alert(critical_reason)

    alerts.sort(key=lambda x: x["time"], reverse=True)

    return {
        "win_fail": win_fail,
        "win_ok": win_ok,
        "lin_fail": lin_fail,
        "lin_ok": lin_ok,
        "total_fail": total_fail,
        "total_ok": win_ok + lin_ok,
        "top_ips": top_ips,
        "critical_alert": critical_alert,
        "critical_reason": critical_reason,
        "alerts": alerts[:20]
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    html_path = BASE_DIR / "index.html"
    return html_path.read_text(encoding="utf-8")