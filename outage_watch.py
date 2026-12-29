import requests
import gzip
import json
import math
from datetime import datetime

NTFY_TOPIC = "tele2-outages-k7x9p"   # ← make sure this is YOUR topic
NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
DATA_URL = "https://lv-outage-data.edge-static.workers.dev/live/window.json.gz"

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
    with open("sites.json") as f:
        sites = json.load(f)

    r = requests.get(DATA_URL, timeout=30)
    data = json.loads(gzip.decompress(r.content))
    pts = data["pts"]

    outages = []
    for i in range(len(pts["c"])):
                # 0 = unplanned, 1 = planned
        if pts["c"][i] not in (0, 1):
            continue
        # Coordinates are stored as lat/lon * 100000
        lon = pts["x"][i] / 100000.0
        lat = pts["y"][i] / 100000.0
        outages.append({"lat": lat, "lon": lon})

    print(f"{datetime.now()} – Active outages (planned + unplanned): {len(outages)}")
    for site in sites:
        name = site["name"]
        lat = site["lat"]
        lon = site["lon"]
        radius = site.get("radius", 1200)   # increased default radius

        nearby = [haversine(lat, lon, o["lat"], o["lon"]) for o in outages]
        nearby = [d for d in nearby if d <= radius]

        if nearby:
            closest = min(nearby)
            msg = f"{name}\nClosest outage: {closest:.0f} m\nTotal nearby: {len(nearby)}"
            print(f"OUTAGE near {name} ({closest:.0f} m)")
            send_ntfy(f"Outage near {name}", msg)
        else:
            print(f"OK – {name}")

if __name__ == "__main__":
    main()
