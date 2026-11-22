from django.contrib import admin
from .models import Guest, RSVP


class GuestAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'is_attending')
    list_filter = ('is_attending',)
    search_fields = ('first_name', 'last_name')


class RSVPAdmin(admin.ModelAdmin):
    list_display = ('guest', 'is_attending', 'submitted_by', 'submitted_at')
    list_filter = ('is_attending',)
    list_select_related = ('guest', 'submitted_by')
    readonly_fields = ('submitted_at',)


admin.site.register(Guest, GuestAdmin)
admin.site.register(RSVP, RSVPAdmin)
