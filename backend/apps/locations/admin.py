from django.contrib import admin

from .models import State, LocalGovernmentArea, City


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    ordering = ("name",)


@admin.register(LocalGovernmentArea)
class LocalGovernmentAreaAdmin(admin.ModelAdmin):
    list_display = ("name", "state", "is_active")
    list_filter = ("state", "is_active")
    search_fields = ("name", "state__name")
    ordering = ("state__name", "name")


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name", "local_government_area", "is_active")
    list_filter = ("local_government_area__state", "is_active")
    search_fields = (
        "name",
        "local_government_area__name",
        "local_government_area__state__name",
    )
    ordering = ("name",)