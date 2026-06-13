from django.db import models
from django.contrib.auth.models import User


class Vehicle(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    vehicle_id = models.CharField(max_length=50)

    vehicle_type = models.CharField(max_length=20)

    battery_capacity = models.FloatField()

    def __str__(self):
        return self.vehicle_id


class BatteryData(models.Model):

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)

    voltage = models.FloatField()

    current = models.FloatField()

    temperature = models.FloatField()

    soc = models.FloatField()

    timestamp = models.DateTimeField(auto_now_add=True)


class ChargingStation(models.Model):

    name = models.CharField(max_length=100)

    latitude = models.FloatField()

    longitude = models.FloatField()

    power_kw = models.IntegerField()

    available_slots = models.IntegerField(default=5)

    queue_length = models.IntegerField(default=0)

    def __str__(self):
        return self.name

class SlotBooking(models.Model):

    STATUS_CHOICES = [
        ('BOOKED', 'Booked'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True)
    station = models.CharField(max_length=200)
    latitude = models.FloatField()
    longitude = models.FloatField()

    slot_date = models.DateField()   # ✅ NEW
    slot_time = models.CharField(max_length=50)

    booking_time = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='BOOKED'
    )

    class Meta:
        unique_together = ('user', 'station', 'slot_date', 'slot_time')

    def __str__(self):
        vehicle_id = self.vehicle.vehicle_id if self.vehicle else "No Vehicle"
        return f"{vehicle_id} - {self.station} ({self.slot_time})"
    
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"
