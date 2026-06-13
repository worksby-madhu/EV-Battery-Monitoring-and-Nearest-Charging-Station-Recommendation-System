from django.urls import path
from . import views

urlpatterns = [

  

    path('', views.user_login, name='login'),
    path('register/', views.register, name='register'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-users/', views.admin_users, name='admin_users'),
    path('admin-vehicles/', views.admin_vehicles, name='admin_vehicles'),
    path('admin-bookings/', views.admin_bookings, name='admin_bookings'),
    path('add-user/', views.add_user, name='add_user'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('vehicles/', views.vehicles, name='vehicles'),
    path('recommendations/', views.recommendations, name='recommendations'),
    path('navigation/', views.navigation, name='navigation'),
    path('book-slot/<int:station_id>/', views.book_slot, name='book_slot'),
    path('cancel-slot/<int:booking_id>/', views.cancel_slot, name='cancel_slot'),
    path('bookings/', views.booking_history, name='booking_history'),
    path('logout/', views.user_logout, name='logout'),
    path('clear-location/', views.clear_location, name='clear_location'),

    # USER & VEHICLE CRUD (PHASE 10)
    path('edit-user/<int:user_id>/', views.edit_user, name='edit_user'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('edit-vehicle/<int:vehicle_id>/', views.edit_vehicle, name='edit_vehicle'),
    path('delete-vehicle/<int:vehicle_id>/', views.delete_vehicle, name='delete_vehicle'),

]