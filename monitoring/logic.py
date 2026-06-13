import math

def calculate_distance(lat1, lon1, lat2, lon2):
    return math.sqrt((lat1 - lat2) ** 2 + (lon1 - lon2) ** 2)

def charging_required(predicted_soc, threshold=30):
    return predicted_soc < threshold

def recommend_station(vehicle_type, bus_lat, bus_lon, stations, battery_soc):

    best_station = None
    best_score = -999

    for station in stations:

        distance = calculate_distance(
            bus_lat,
            bus_lon,
            station.latitude,
            station.longitude
        )

        compatibility = 1

        if vehicle_type == "bus" and station.power_kw < 80:
            compatibility = 0

        route_score = calculate_route_score(
            distance,
            station.power_kw,
            station.queue_length,
            station.available_slots,
            battery_soc
        )

        final_score = route_score + compatibility

        if final_score > best_score:
            best_score = final_score
            best_station = station

    return best_station

# ---------- BEST ROUTE LOGIC ----------
def calculate_route_score(distance, power, queue, slots, battery):

    # emergency mode → nearest route
    if battery < 15:
        return -distance * 10

    score = (
        (0.4 * power)
        - (0.3 * distance)
        - (0.2 * queue)
        + (0.1 * slots)
    )

    return score
