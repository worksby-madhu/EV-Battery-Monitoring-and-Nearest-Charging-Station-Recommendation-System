import math


def choose_best_station(lat, lon, stations, battery_soc):

    best_station = None
    best_score = 999

    for s in stations:

        distance = math.sqrt((lat - s["lat"])**2 + (lon - s["lon"])**2)

        queue = s["queue_length"]
        slots = s["available_slots"]
        power = s["power_kw"]

        # AI scoring formula
        score = (
            distance * 0.5 +
            queue * 0.3 -
            slots * 0.2 -
            power * 0.05
        )

        # battery safety check
        if battery_soc < 20:
            score += distance * 0.5

        if score < best_score:
            best_score = score
            best_station = s

    return best_station