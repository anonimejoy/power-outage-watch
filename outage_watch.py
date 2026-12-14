import requests
import gzip
import json
import math
from datetime import datetime

# ============== CONFIG ==============
NTFY_TOPIC = "tele2-outages-k7x9p"   # ← CHANGE THIS to your topic
# ====================================

NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
DATA_URL = "https://lv-outage-data.edge-static.workers.dev/live/window.json.gz"

def mercator_to_wgs84(x, y):
    lon = (x / 20037508.34) * 180.0
    lat = (y / 20037508.34) * 180.0
    lat = 180.0 / math.pi * (2 * math.atan(math.exp(lat * math.pi / 180.0)) - math.pi / 2)
    return lat, lon

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1-a))

def send_ntfy(title, message):
    requests.post(
        NTFY_URL,
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": "5",
            "Tags": "warning,electric_plug"
        },
        timeout=15
    )

def main():
    # Load sites
    with open("sites.json") as f:
        sites = json.load(f)

    # Fetch outages
    r = requests.get(DATA_URL, timeout=30)
    data = json.loads(gzip.decompress(r.content))
    pts = data["pts"]

    outages = []
    for i in range(len(pts["c"])):
        if pts["c"][i] not in (0, 1):  # only active + new
            continue
        lat, lon = mercator_to_wgs84(pts["x"][i], pts["y"][i])
        outages.append({"lat": lat, "lon": lon})

    print(f"{datetime.now()} – Active/new outages: {len(outages)}")

    for site in sites:
        name = site["name"]
        lat = site["lat"]
        lon = site["lon"]
        radius = site.get("radius", 800)

        nearby = []
        for o in outages:
            dist = haversine(lat, lon, o["lat"], o["lon"])
            if dist <= radius:
                nearby.append(dist)

        if nearby:
            closest = min(nearby)
            msg = f"{name}\nClosest outage: {closest:.0f} m\nTotal nearby: {len(nearby)}"
            print(f"OUTAGE near {name} ({closest:.0f} m)")
            send_ntfy(f"Outage near {name}", msg)
        else:
            print(f"OK – {name}")

if __name__ == "__main__":
    main()
