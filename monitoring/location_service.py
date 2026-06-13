import requests

def get_coordinates_from_city(city_name):
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": city_name,
        "format": "json",
        "limit": 1
    }

    headers = {
        "User-Agent": "EV-Charging-App"
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        data = response.json()

        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])

    except:
        pass

    return None, None

def get_city_from_coordinates(lat, lon):
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "lat": lat,
        "lon": lon,
        "format": "json"
    }
    headers = {
        "User-Agent": "EV-Charging-App"
    }
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        data = response.json()
        if data and "address" in data:
            addr = data["address"]
            city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("suburb") or addr.get("county") or "Unknown Location"
            return city
    except:
        pass
    return "Current GPS Location"