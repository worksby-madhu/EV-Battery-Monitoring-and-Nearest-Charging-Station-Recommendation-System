import random


# ---------- START BATTERY ----------
def get_initial_battery():
    return random.randint(60, 100)


# ---------- BATTERY DRAIN ----------
def drain_battery(current_soc):
    # battery reduces slowly (like real vehicle)
    drain = random.randint(1, 5)
    return max(current_soc - drain, 0)


# ---------- ROUTE DISTANCE ----------
def simulate_route_distance():
    return random.randint(5, 40)


# ---------- ARRIVAL BATTERY ----------
def estimate_arrival_soc(current_soc, distance):
    return max(current_soc - (distance * 2), 0)