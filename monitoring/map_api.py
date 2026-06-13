import csv
import os
import math
import random
from django.conf import settings

_REAL_STATIONS_DATA = []

def get_real_stations():
    global _REAL_STATIONS_DATA
    if not _REAL_STATIONS_DATA:
        try:
            csv_path = os.path.join(settings.BASE_DIR, 'ev-charging-stations-india.csv')
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader, None) # skip header
                for row in reader:
                    if row and len(row) >= 6:
                        try:
                            name = row[0].strip()
                            # Use random seed based on name to keep data visually consistent across requests
                            rng = random.Random(name)
                            _REAL_STATIONS_DATA.append({
                                'name': name,
                                'state': row[1].strip(),
                                'city': row[2].strip(),
                                'lat': float(row[4]),
                                'lon': float(row[5]),
                                'power_kw': rng.choice([50, 60, 80, 100, 120, 150, 200]),
                                'available_slots': rng.randint(0, 6),
                                'queue_length': rng.randint(0, 3)
                            })
                        except ValueError:
                            pass
        except Exception as e:
            print("Error loading stations CSV:", e)
    return _REAL_STATIONS_DATA

def get_nearby_stations(lat, lon, city_name=None):
    """
    Find stations exclusively from the dataset within 50km radius.
    OpenStreetMap API and dynamic fallbacks have been completely removed.
    """
    stations = get_real_stations()
    nearby = []
    
    for s in stations:
        dist = math.hypot(s['lat'] - lat, s['lon'] - lon) * 111 # Approximate km
        if dist < 50:
            nearby.append(s)
            
    # Sort by closest first
    nearby.sort(key=lambda x: math.hypot(x['lat'] - lat, x['lon'] - lon))
    return nearby[:25] # Return top 25

def get_route_stations(lat, lon, dest_lat, dest_lon, trip_distance, city_name=None):
    """
    Find stations exclusively from the dataset along the plotted trip vector.
    """
    stations = get_real_stations()
    route_stations = []
    seen = set()
    
    # Check 15 points along the route from 25% way mark to 100%
    for i in range(15):
        f = 0.25 + (0.75 * (i / 14.0))
        p_lat = lat + f * (dest_lat - lat)
        p_lon = lon + f * (dest_lon - lon)
        
        for s in stations:
            if s['name'] in seen: 
                continue
                
            dist = math.hypot(s['lat'] - p_lat, s['lon'] - p_lon) * 111
            
            # If a station is within 30km of this route waypoint
            if dist < 30:
                st = dict(s)
                st['route_fraction'] = f
                route_stations.append(st)
                seen.add(s['name'])
                
    # Sort them progressively by how far along the route they appear
    route_stations.sort(key=lambda x: x['route_fraction'])
    return route_stations

def get_rescue_stations(lat, lon, city_name=None):
    """
    Generate dynamic charging points near the user with strictly generic names.
    """
    import random
    all_stations = get_real_stations()
    if not all_stations: return []
    
    # Use location-based seeding to ensure stations stay the same for the same area
    # Round to 2 decimal places to provide ~1.1km stability
    seed_key = f"{lat:.2f}_{lon:.2f}"
    rng = random.Random(seed_key)
    
    generic_names = [
        "EV Charging Station", "Rapid EV Hub", "Power Point EV", 
        "ElectroCharge Station", "GreenVolt Charging", "VoltSync Hub",
        "SparkEV Point", "SmartCharge Station", "Efficient EV Hub",
        "CleanPower Charge"
    ]
    rng.shuffle(generic_names)

    rescue_points = []
    count = 3 # Increased to 3
    
    for i in range(count):
        # Increased spread for better visibility (approx up to 5-6km)
        offset_lat = rng.uniform(0.005, 0.05) * rng.choice([-1, 1])
        offset_lon = rng.uniform(0.005, 0.05) * rng.choice([-1, 1])
        
        # Use strictly generic names from our pool (deterministically selected)
        base_name = generic_names[i % len(generic_names)]
        station_name = base_name
            
        if i > 0: station_name += f" {chr(65+i)}"

        rescue_points.append({
            'name': station_name,
            'lat': lat + offset_lat,
            'lon': lon + offset_lon,
            'power_kw': rng.choice([50, 60, 80, 120]),
            'available_slots': rng.randint(1, 4),
            'queue_length': 0,
            'is_rescue': True
        })
        
    return rescue_points