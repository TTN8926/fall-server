from flask import Flask, request, jsonify
import requests
import time

app = Flask(__name__)

HERE_API_KEY = "NSAR_bxH2bJvZbaLNmEnlIbXrQ059CHSa2RNrpSDcnw"

latest_data = {
    "lat": 0,
    "lng": 0,
    "accuracy": -1,
    "address": "",
    "accel_g": 0,
    "gyro": 0,
    "roll": 0,
    "pitch": 0,
    "is_falling": False,
    "uptime": 0,
    "updated_at": 0
}


def wifi_to_location(wlan):
    url = f"https://pos.ls.hereapi.com/positioning/v1/locate?apiKey={HERE_API_KEY}"
    response = requests.post(url, json={"wlan": wlan}, timeout=15)

    print("POSITIONING status:", response.status_code)
    print("POSITIONING body:", response.text)

    if response.status_code != 200:
        raise Exception(f"HERE positioning {response.status_code}: {response.text}")

    data = response.json()

    if "location" not in data:
        raise Exception(f"Invalid HERE positioning response: {data}")

    lat = data["location"]["lat"]
    lng = data["location"]["lng"]
    accuracy = data["location"].get("accuracy", data.get("accuracy", -1))

    return lat, lng, accuracy


def reverse_geocode(lat, lng):
    url = "https://revgeocode.search.hereapi.com/v1/revgeocode"
    params = {
        "at": f"{lat},{lng}",
        "lang": "vi-VN",
        "limit": 1,
        "apiKey": HERE_API_KEY
    }

    response = requests.get(url, params=params, timeout=15)

    print("REVGEOCODE status:", response.status_code)
    print("REVGEOCODE body:", response.text)

    if response.status_code != 200:
        return "Khong tim thay dia chi"

    data = response.json()
    items = data.get("items", [])

    if not items:
        return "Khong tim thay dia chi"

    return items[0].get("address", {}).get("label", "Khong tim thay dia chi")


@app.route("/locate", methods=["POST"])
def locate():
    global latest_data

    try:
        data = request.get_json(force=True)

        print("\n=== RECEIVED WLAN FROM ESP32 ===")
        print(data)

        wlan = data.get("wlan", [])
        if not wlan:
            return jsonify({"error": "no wlan data"}), 400

        lat, lng, accuracy = wifi_to_location(wlan)
        address = reverse_geocode(lat, lng)

        result = {
            "lat": lat,
            "lng": lng,
            "accuracy": accuracy,
            "address": address,
            "maps_link": f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"
        }

        latest_data.update(result)
        latest_data["updated_at"] = time.time()

        print("\n=== LOCATION RESULT TO ESP32 ===")
        print(result)

        return jsonify(result), 200

    except Exception as e:
        print("\n=== LOCATION ERROR ===")
        print(str(e))
        return jsonify({"error": str(e)}), 500


@app.route("/update", methods=["POST"])
def update():
    global latest_data

    data = request.get_json(force=True)

    print("\n=== REALTIME DATA FROM ESP32 ===")
    print(data)

    latest_data.update(data)
    latest_data["updated_at"] = time.time()

    return jsonify({"ok": True}), 200


@app.route("/data", methods=["GET"])
def get_data():
    return jsonify(latest_data), 200


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "server running",
        "routes": ["/locate", "/update", "/data"]
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)