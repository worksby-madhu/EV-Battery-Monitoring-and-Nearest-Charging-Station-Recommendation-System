from django.contrib import admin
from .models import Vehicle, BatteryData, ChargingStation, SlotBooking, UserProfile

admin.site.register(UserProfile)

@admin.register(SlotBooking)
class SlotBookingAdmin(admin.ModelAdmin):
    list_display = ('station', 'slot_date', 'slot_time', 'user', 'status', 'booking_time')
    list_filter = ('station', 'slot_date', 'status')
    search_fields = ('station', 'user__username', 'vehicle__vehicle_id')
    date_hierarchy = 'slot_date'

admin.site.register(Vehicle)
admin.site.register(BatteryData)
admin.site.register(ChargingStation)
