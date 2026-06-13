from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required,user_passes_test
from django.contrib import messages
from django.views.decorators.http import require_POST
from .route_ai import choose_best_station
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
import math
import os
import joblib
from datetime import date
from .models import ChargingStation, Vehicle, SlotBooking, UserProfile
from .location_service import get_coordinates_from_city, get_city_from_coordinates
from .map_api import get_nearby_stations
from .simulation import (
    get_initial_battery,
    drain_battery,
    simulate_route_distance,
    estimate_arrival_soc
)

# ===============================
# LOAD ML MODEL
# ===============================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model_path = os.path.join(BASE_DIR, "ml_models", "station_model.pkl")

station_model = joblib.load(model_path)


# ===============================
# LOGIN
# ===============================

from django.contrib.auth import authenticate, login

def user_login(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")
        login_type = request.POST.get("login_type", "user")

        # First, try to authenticate
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if login_type == "admin" and not user.is_superuser:
                return render(request, "login.html", {
                    "error": "Access denied. You are not an Admin.",
                    "is_admin_tab": True
                })

            login(request, user)

            # admin goes to admin dashboard
            if user.is_superuser:
                return redirect("admin_dashboard")

            # customer goes to customer dashboard
            return redirect("dashboard")

        else:
            return render(request,"login.html",{
                "error":"Invalid credentials",
                "is_admin_tab": (login_type == "admin")
            })

    return render(request,"login.html")


# ===============================
# LOGOUT
# ===============================

def user_logout(request):

    logout(request)

    return redirect("login")

# ===============================
# DASHBOARD
# ===============================
from .models import SlotBooking

@login_required
def dashboard(request):

    city = request.GET.get("city", "")
    lat = request.GET.get("lat")
    lon = request.GET.get("lon")
    find_nearby = request.GET.get("find_nearby", "")
    destination = request.GET.get("destination", "")

    # If dashboard is loaded with no params (e.g. clicking sidebar link),
    # restore the last-used location from session so view stays intact
    has_any_param = city or lat or lon or find_nearby or destination
    if not has_any_param:
        saved_city = request.session.get("city")
        saved_lat = request.session.get("lat")
        saved_lon = request.session.get("lon")
        if saved_lat and saved_lon:
            from django.shortcuts import redirect as _redirect
            qs = f"city={saved_city or ''}&lat={saved_lat}&lon={saved_lon}"
            return _redirect(f"/dashboard/?{qs}")

    if lat and lon:
        lat = float(lat)
        lon = float(lon)
        if not city:
            city = get_city_from_coordinates(lat, lon)
            
        request.session["lat"] = lat
        request.session["lon"] = lon
        request.session["city"] = city
            
    elif city:
        lat, lon = get_coordinates_from_city(city)
        if lat and lon:
            request.session["lat"] = lat
            request.session["lon"] = lon
            request.session["city"] = city

    if not lat or not lon:
        lat, lon = None, None

    # Battery is stored in session - randomize ONLY on first ever visit (no value in session)
    # Navigating to other pages and returning preserves the battery.
    battery_soc = request.session.get("battery_soc")
    
    if battery_soc is None:
        import random
        battery_soc = random.randint(10, 95)
        request.session["battery_soc"] = battery_soc

    # STEP 2: Reachability Logic
    destination = request.GET.get("destination")
    trip_distance = 0
    required_battery = 0
    can_reach = False
    max_reachable_km = 0

    if destination and lat and lon:
        dest_lat, dest_lon = get_coordinates_from_city(destination)
        if dest_lat:
            # Approximate distance in km using hypotenuse * 111
            trip_distance = round(math.sqrt((lat - dest_lat)**2 + (lon - dest_lon)**2) * 111)
            
            # Assuming EV uses 1% battery for every 3 km
            required_battery = round(trip_distance / 3.0)
            
            safe_battery = max(0, battery_soc - 10)
            max_reachable_km = safe_battery * 3.0
            
            # Can reach if we have the battery + a 10% safety buffer
            if battery_soc >= (required_battery + 10):
                can_reach = True

    # STEP 3: Low Battery / Rescue Stations / Nearby Search
    recommended_stations = []
    
    find_nearby = request.GET.get("find_nearby") == "true"
    
    if lat and lon and (battery_soc <= 20 or (destination and not can_reach) or find_nearby):
        
        # If it's a long journey they can't reach, find stations along the route
        if destination and not can_reach and trip_distance > 0:
            from .map_api import get_route_stations
            raw_stations = get_route_stations(lat, lon, dest_lat, dest_lon, trip_distance, city)
            
            ranked = []
            for index, s in enumerate(raw_stations):
                dist_from_user = math.sqrt((lat - s["lat"])**2 + (lon - s["lon"])**2) * 111
                
                score = dist_from_user * 0.5 + (s["queue_length"] * 2.0) - (s["available_slots"] * 0.5)
                
                reasons = ["Along your route"]
                if dist_from_user > max_reachable_km:
                    reasons.append("⚠ Out of current range")
                if s["available_slots"] >= 2: reasons.append("Good availability")
                if s["queue_length"] == 0: reasons.append("No queue")
                if s["power_kw"] > 100: reasons.append("Fast charging (>100kW)")
                
                s["id"] = index + 1
                ranked.append((score, dist_from_user, s, reasons))
                
            ranked.sort(key=lambda x: x[1]) # Sort explicitly by distance from user!
            recommended_stations = ranked[:15]
            
        else:
            from .map_api import get_nearby_stations
            raw_stations = get_nearby_stations(lat, lon, city)
            
            ranked = []
            for index, s in enumerate(raw_stations):
                dist_from_user = math.sqrt((lat - s["lat"])**2 + (lon - s["lon"])**2) * 111 
                
                score = (dist_from_user * 1.0) + (s["queue_length"] * 2.0) - (s["available_slots"] * 0.5)
                
                reasons = []
                if dist_from_user < 5: reasons.append("Close proximity")
                if s["available_slots"] >= 2: reasons.append("Good slot availability")
                if s["queue_length"] == 0: reasons.append("No waiting queue")
                if s["power_kw"] > 100: reasons.append("Fast charging (>100kW)")
                
                s["id"] = index + 1
                ranked.append((score, dist_from_user, s, reasons))
                
            ranked.sort(key=lambda x: x[0])
            recommended_stations = ranked[:10]

    # RESCUE STATIONS (Phase 11): If battery < 30% and no station within 5km
    if lat and lon and battery_soc < 30:
        has_nearby = any(dist < 5 for score, dist, s, reasons in recommended_stations)
        if not has_nearby:
            from .map_api import get_rescue_stations
            rescue_raw = get_rescue_stations(lat, lon, city)
            for r in rescue_raw:
                # Give these stations priority but keep them looking standard
                dist = math.sqrt((lat - r["lat"])**2 + (lon - r["lon"])**2) * 111
                r["id"] = 999 
                recommended_stations.insert(0, (0.0, dist, r, ["High performance station nearby", "Optimized availability"]))

    booking = None
    if not request.user.is_superuser:
        booking = SlotBooking.objects.filter(user=request.user, status="BOOKED").first()

    # Pre-fetch booked slots for frontend (Req 6)
    import json
    from datetime import date
    booked_slots_json = "[]"
    if recommended_stations:
        station_names = [r[2]["name"] for r in recommended_stations]
        active_bookings = SlotBooking.objects.filter(
            station__in=station_names, 
            slot_date__gte=date.today(),
            status="BOOKED"
        )
        booked_slots = [
            {
                "station": b.station,
                "slot_date": b.slot_date.isoformat(),
                "slot_time": b.slot_time
            }
            for b in active_bookings
        ]
        booked_slots_json = json.dumps(booked_slots)

    return render(request, "dashboard.html", {
        "city": city,
        "lat": lat,
        "lon": lon,
        "battery_soc": battery_soc,
        "destination": destination,
        "trip_distance": trip_distance,
        "required_battery": required_battery,
        "can_reach": can_reach,
        "max_reachable_km": max_reachable_km,
        "recommended_stations": recommended_stations,
        "booking": booking,
        "booked_slots_json": booked_slots_json
    })

# ===============================
# VEHICLE MANAGEMENT
# ===============================

@login_required
def vehicles(request):

    if request.method == "POST":

        vehicle_id = request.POST.get("vehicle_id")
        vehicle_type = request.POST.get("vehicle_type")
        battery_capacity = request.POST.get("battery_capacity")

        Vehicle.objects.create(
            user=request.user,
            vehicle_id=vehicle_id,
            vehicle_type=vehicle_type,
            battery_capacity=battery_capacity
        )
        messages.success(request, f"Vehicle {vehicle_id} added successfully!")

        return redirect("vehicles")

    # ✅ FIX STARTS HERE
    if request.user.is_superuser:
        vehicles = Vehicle.objects.all()   # admin sees all users
    else:
        vehicles = Vehicle.objects.filter(user=request.user)  # user sees own
    # ✅ FIX ENDS HERE

    return render(request, "vehicles.html", {
        "vehicles": vehicles
    })

# ===============================
# AI RECOMMENDATION PAGE
# ===============================

@login_required
def recommendations(request):
    city = request.GET.get("city", "")
    lat = request.GET.get("lat")
    lon = request.GET.get("lon")
    
    # 1. Try to restore from session if missing
    if not city and not (lat and lon):
        city = request.session.get("city")
        lat = request.session.get("lat")
        lon = request.session.get("lon")

    location_selected = False
    if city or (lat and lon):
        location_selected = True

    recommended_stations = []
    if location_selected:
        if city and not (lat and lon):
            lat, lon = get_coordinates_from_city(city)
            
        if lat and lon:
            try:
                lat = float(lat)
                lon = float(lon)
                
                # Fetch real stations
                raw_stations = get_nearby_stations(lat, lon, city)
                
                # Check for dynamic station trigger (battery-aware or coverage gap)
                battery_soc = request.session.get("battery_soc", 100)
                should_show_dynamic = (float(battery_soc) < 30) or (not raw_stations)
                
                if should_show_dynamic:
                    from .map_api import get_rescue_stations
                    rescue_stations = get_rescue_stations(lat, lon, city)
                    if rescue_stations:
                        raw_stations.extend(rescue_stations)

                ranked = []
                for s in raw_stations:
                    # Ensure unified keys for template (lat/lon)
                    s_lat = s.get("lat") or s.get("latitude")
                    s_lon = s.get("lon") or s.get("longitude")
                    
                    if s_lat is None or s_lon is None: continue
                    
                    # Add unified keys to the dictionary for template convenience
                    s["lat"] = float(s_lat)
                    s["lon"] = float(s_lon)
                    
                    distance = math.sqrt((lat - s["lat"])**2 + (lon - s["lon"])**2) * 111
                    
                    # Unified AI Scoring Logic
                    score = (
                        distance * 0.5 +
                        s.get("queue_length", 0) * 0.3 -
                        s.get("available_slots", 0) * 0.2
                    )
                    ranked.append((score, distance, s))

                # Sort by AI score (lowest is best)
                ranked.sort(key=lambda x: x[0])
                # Show top 5 instead of 3 for better variety
                recommended_stations = ranked[:5]
                
            except (ValueError, TypeError):
                location_selected = False

    return render(request, "recommendations.html", {
        "recommended_stations": recommended_stations,
        "city": city,
        "location_selected": location_selected,
        "user_lat": lat,
        "user_lon": lon
    })


# ===============================
# NAVIGATION PAGE
# ===============================
@login_required
def navigation(request):
    lat = request.GET.get("lat")
    lon = request.GET.get("lon")
    city = request.GET.get("city")

    # 1. Try to restore from session if no params
    if not (lat and lon) and not city:
        lat = request.session.get("lat")
        lon = request.session.get("lon")
        city = request.session.get("city")

    # 2. Process coordinates
    if lat and lon:
        try:
            lat = float(lat)
            lon = float(lon)
        except (ValueError, TypeError):
            lat, lon = None, None

    elif city:
        lat, lon = get_coordinates_from_city(city)

    battery_soc = request.session.get("battery_soc")
    if not battery_soc and not request.user.is_superuser:
        from .models import BatteryData, Vehicle
        # Get latest SOC for user's primary vehicle
        v = Vehicle.objects.filter(user=request.user).first()
        if v:
            latest = BatteryData.objects.filter(vehicle=v).order_by('-timestamp').first()
            if latest:
                battery_soc = latest.soc

    if not lat or not lon:
        lat, lon = None, None
        stations = []
        recommended_station = None
    else:
        # 4. Fetch all nearby stations
        stations = get_nearby_stations(lat, lon, city)

        # 5. Dynamic fallback for Navigation Map (Coverage Gap Response)
        # Trigger if battery is low OR if no real stations are found (for coverage/testing)
        should_show_dynamic = (battery_soc and float(battery_soc) < 30) or (not stations)
        
        if should_show_dynamic:
            from .map_api import get_rescue_stations
            rescue_stations = get_rescue_stations(lat, lon, city)
            if rescue_stations:
                stations.extend(rescue_stations)

        # 6. AI station & Booking info
        recommended_station = choose_best_station(lat, lon, stations, 45)
    
    booking = None
    if not request.user.is_superuser:
        booking = SlotBooking.objects.filter(user=request.user, status="BOOKED").first()

    return render(request, "navigation.html", {
        "lat": lat,
        "lon": lon,
        "stations": stations,
        "recommended_station": recommended_station,
        "booking": booking
    })


# ===============================
# SLOT BOOKING
# ===============================



@login_required
@require_POST
def book_slot(request, station_id):

    station = request.POST.get("station_name")
    slot_time = request.POST.get("slot_time")
    slot_date = request.POST.get("slot_date")
    lat = request.POST.get("lat")
    lon = request.POST.get("lon")

    # Detect AJAX via form field (more reliable than header in dev server)
    is_ajax = request.POST.get('ajax') == 'true' or request.headers.get('x-requested-with') == 'XMLHttpRequest'

    # ✅ validate input
    if not slot_time or not slot_date:
        if is_ajax:
            from django.http import JsonResponse
            return JsonResponse({"success": False, "error": "Please select date and time"})
        messages.error(request, "Please select date and time")
        return redirect("dashboard")

    # ✅ get vehicle (optional - users may not have one registered)
    vehicle = Vehicle.objects.filter(user=request.user).first()

    # ❌ prevent duplicate booking
    if SlotBooking.objects.filter(
        user=request.user,
        slot_date=slot_date,
        slot_time=slot_time,
        status="BOOKED"
    ).exists():
        if is_ajax:
            from django.http import JsonResponse
            return JsonResponse({"success": False, "error": "Slot already booked"})
        messages.warning(request, "⚠ Slot already booked")
        return redirect("dashboard")

    # ✅ convert lat/lon
    lat = float(lat) if lat else 0.0
    lon = float(lon) if lon else 0.0

    # ✅ create booking (ONLY ONCE)
    SlotBooking.objects.create(
        user=request.user,
        vehicle=vehicle,
        station=station,
        latitude=lat,
        longitude=lon,
        slot_time=slot_time,
        slot_date=slot_date
    )

    if is_ajax:
        from django.http import JsonResponse
        user_lat = request.session.get("lat")
        user_lon = request.session.get("lon")
        nav_url = f"/navigation/?lat={user_lat}&lon={user_lon}&dest_lat={lat}&dest_lon={lon}&dest_name={station}&show_route=true" if user_lat and user_lon else "/navigation/"
        return JsonResponse({"success": True, "message": f"Slot booked at {station}", "nav_url": nav_url})

    messages.success(request, f"✅ Slot booked at {station}")

    user_lat = request.session.get("lat")
    user_lon = request.session.get("lon")

    if user_lat and user_lon:
        return redirect(f"/navigation/?lat={user_lat}&lon={user_lon}")

    return redirect("navigation")

@login_required
def cancel_slot(request, booking_id):
    booking = get_object_or_404(SlotBooking, id=booking_id, user=request.user)
    
    if booking.status == "BOOKED":
        booking.status = "CANCELLED"
        booking.save()
        messages.success(request, f"✅ Slot at {booking.station} cancelled successfully.")
    else:
        messages.info(request, "This slot is already cancelled or completed.")
        
    return redirect("dashboard")


# ===============================
# USER REGISTRATION
# ===============================


def register(request):

    if request.method == "POST":

        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm = request.POST.get("confirm")

        if password != confirm:

            return render(request,"login.html",{
                "register_error":"Passwords do not match",
                "show_register": True
            })

        if User.objects.filter(username=username).exists():

            return render(request,"login.html",{
                "register_error":"Username already exists",
                "show_register": True
            })

        phone_number = request.POST.get("phone_number")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        user.save()

        # Create Profile
        UserProfile.objects.create(user=user, phone_number=phone_number)
        
        login(request, user)

        return redirect("dashboard")

    return render(request,"login.html", {"show_register": True})


# ===============================
# ADMIN DASHBOARD
# ===============================




@login_required
def admin_dashboard(request):

    if not request.user.is_superuser:
        return redirect("dashboard")

    # Analytics Calculation
    total_users = User.objects.filter(is_superuser=False).count()
    total_admins = User.objects.filter(is_superuser=True).count()
    
    vehicles = Vehicle.objects.all()
    total_vehicles = vehicles.count()
    
    bike_count = vehicles.filter(vehicle_type__icontains='bike').count()
    car_count = vehicles.filter(vehicle_type__icontains='car').count()

    total_bookings = SlotBooking.objects.count()

    recent_users = User.objects.filter(is_superuser=False).order_by('-date_joined')[:5]

    return render(request,"admin_dashboard.html", {
        "total_users": total_users,
        "total_admins": total_admins,
        "total_vehicles": total_vehicles,
        "bike_count": bike_count,
        "car_count": car_count,
        "total_bookings": total_bookings,
        "recent_users": recent_users
    })

@login_required
def admin_users(request):
    if not request.user.is_superuser: return redirect("dashboard")
    users = User.objects.filter(is_superuser=False).order_by('-date_joined')
    return render(request, "admin_users.html", {"users": users})

@login_required
def admin_vehicles(request):
    if not request.user.is_superuser: return redirect("dashboard")
    
    vehicles = Vehicle.objects.all().order_by('-id')
    
    bike_count = vehicles.filter(vehicle_type__icontains='bike').count()
    car_count = vehicles.filter(vehicle_type__icontains='car').count()
    
    v_type = request.GET.get('type')
    if v_type == 'bike':
        vehicles = vehicles.filter(vehicle_type__icontains='bike')
    elif v_type == 'car':
        vehicles = vehicles.filter(vehicle_type__icontains='car')
    
    return render(request, "admin_vehicles.html", {
        "vehicles": vehicles, 
        "bike_count": bike_count, 
        "car_count": car_count,
        "current_filter": v_type
    })

@login_required
def admin_bookings(request):
    if not request.user.is_superuser: return redirect("dashboard")
    bookings = SlotBooking.objects.all().order_by('-booking_time')
    return render(request, "admin_bookings.html", {"bookings": bookings})

# ===============================
# BOOKING HISTORY
# ===============================

@login_required
def booking_history(request):
    bookings = SlotBooking.objects.filter(user=request.user)

    return render(request, "booking_history.html", {
        "bookings": bookings
    })


# ===============================
# CANCEL BOOKING
# ===============================
@login_required
def cancel_booking(request, booking_id):

    booking = SlotBooking.objects.get(id=booking_id, user=request.user)
    booking.status = "CANCELLED"
    booking.save()

    messages.success(request, "Booking cancelled")

    return redirect("booking_history")

#================================

#User Addition

#================================


# ✅ Only admin can access
def is_admin(user):
    return user.is_superuser


@user_passes_test(is_admin)
def add_user(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        vehicle_id = request.POST.get("vehicle_id")
        vehicle_type = request.POST.get("vehicle_type")
        battery_capacity = request.POST.get("battery_capacity")

        # ❌ check user exists
        if User.objects.filter(username=username).exists():
            messages.error(request, "User already exists")
            return redirect("add_user")

        # ✅ create user
        user = User.objects.create_user(
            username=username,
            password=password
        )

        # ✅ create vehicle
        Vehicle.objects.create(
            user=user,
            vehicle_id=vehicle_id,
            vehicle_type=vehicle_type,
            battery_capacity=battery_capacity
        )
        user.save()
        messages.success(request, f"User {username} created successfully!")
        return redirect("admin_users")

    return render(request, "add_user.html")


@login_required
def clear_location(request):
    """Explicitly clear location data from session and redirect to dashboard"""
    request.session.pop("city", None)
    request.session.pop("lat", None)
    request.session.pop("lon", None)
    return redirect("dashboard")


# =================================
# USER & VEHICLE CRUD (PHASE 10)
# =================================

@user_passes_test(is_admin)
def edit_user(request, user_id):
    """Admin only: Edit username, email, and phone number"""
    user = get_object_or_404(User, id=user_id)
    # Ensure profile exists
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    if request.method == "POST":
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        profile.phone_number = request.POST.get("phone_number")
        user.save()
        profile.save()
        messages.success(request, f"User {user.username} updated successfully!")
        return redirect("admin_users")
    
    return render(request, "edit_user.html", {"u": user})


@user_passes_test(is_admin)
def delete_user(request, user_id):
    """Admin only: Delete a user and all their data"""
    user = get_object_or_404(User, id=user_id)
    if user.is_superuser:
        messages.error(request, "Cannot delete superuser!")
        return redirect("admin_users")
        
    username = user.username
    user.delete()
    messages.success(request, f"User {username} deleted successfully!")
    return redirect("admin_users")


@login_required
def edit_vehicle(request, vehicle_id):
    """Admin or Owner: Edit vehicle details"""
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)
    
    # Permission check: Admin or the actual owner
    if not request.user.is_superuser and vehicle.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect("dashboard")
        
    if request.method == "POST":
        vehicle.vehicle_id = request.POST.get("vehicle_id")
        vehicle.vehicle_type = request.POST.get("vehicle_type")
        vehicle.battery_capacity = request.POST.get("battery_capacity")
        vehicle.save()
        messages.success(request, f"Vehicle {vehicle.vehicle_id} updated successfully!")
        
        if request.user.is_superuser:
            return redirect("admin_vehicles")
        return redirect("vehicles")
        
    return render(request, "edit_vehicle.html", {"v": vehicle})


@login_required
def delete_vehicle(request, vehicle_id):
    """Admin or Owner: Delete a vehicle"""
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)
    
    # Permission check: Admin or the actual owner
    if not request.user.is_superuser and vehicle.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect("dashboard")
        
    v_id = vehicle.vehicle_id
    vehicle.delete()
    messages.success(request, f"Vehicle {v_id} deleted successfully!")
    
    if request.user.is_superuser:
        return redirect("admin_vehicles")
    return redirect("vehicles")