import os, random, time
from datetime import datetime, timezone

LOG_FILE = "/logs/api.log"
SPIKE_FLAG = "/logs/SPIKE"   # touch karo -> error spike shuru

services = {
    "payment": ["/api/pay", "/api/refund"],
    "auth":    ["/api/login", "/api/logout"],
    "orders":  ["/api/orders", "/api/orders/status"],
    "search":  ["/api/search"],
}

def pick_status(spike):
    r = random.random()
    err_rate = 0.60 if spike else 0.08
    if r < err_rate:
        return random.choice([500, 500, 502, 503, 504])
    if r < err_rate + 0.07:
        return random.choice([400, 401, 404])
    return 200

os.makedirs("/logs", exist_ok=True)
print("Log generator started. Spike ke liye: touch /logs/SPIKE", flush=True)

with open(LOG_FILE, "a", buffering=1) as f:
    while True:
        spike = os.path.exists(SPIKE_FLAG)
        svc = random.choice(list(services))
        endpoint = random.choice(services[svc])
        status = pick_status(spike)
        level = "ERROR" if status >= 500 else ("WARN" if status >= 400 else "INFO")
        base = random.randint(40, 400)
        latency = base * random.randint(3, 8) if status >= 500 else base
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write(f"{ts} {level} {svc} {endpoint} {status} {latency}ms user={random.randint(100, 999)}\n")
        time.sleep(random.uniform(0.1, 0.6))
