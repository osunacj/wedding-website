from django.urls import path, re_path

from guests.views import home, export_guests, dashboard, gift_account, guest_search

urlpatterns = [
    re_path(r'^$', home, name='home'),
    path('gift-accounts/<int:index>/', gift_account, name='gift-account'),
    path('rsvp/guests/', guest_search, name='rsvp-guest-search'),
    re_path(r'^dashboard/$', dashboard, name='dashboard'),
    re_path(r'^guests/export$', export_guests, name='export-guest-list'),
]
