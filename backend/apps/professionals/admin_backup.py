
from django.contrib import admin

from .models import ProfessionalProfile, ProfessionalLocation


@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):

    list_display = (
        "display_name",
        "user",
        "professional_type",
        "service_mode",
        "verification_status",
        "is_available",
        "created_at",
    )

    list_filter = (
        "professional_type",
        "service_mode",
        "verification_status",
        "is_available",
    )

    search_fields = (
        "display_name",
        "user__email",
        "user__first_name",
        "user__last_name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    actions = [
        "approve_professionals",
        "reject_professionals",
        "mark_pending",
    ]

    @admin.action(description="Approve selected professionals")
    def approve_professionals(self, request, queryset):
        queryset.update(
            verification_status="APPROVED",
            is_available=True,
        )

        self.message_user(
            request,
            "Selected professionals have been approved.",
        )

    @admin.action(description="Reject selected professionals")
    def reject_professionals(self, request, queryset):
        queryset.update(
            verification_status="REJECTED",
            is_available=False,
        )

        self.message_user(
            request,
            "Selected professionals have been rejected.",
        )

    @admin.action(description="Move selected professionals to pending")
    def mark_pending(self, request, queryset):
        queryset.update(
            verification_status="PENDING",
            is_available=False,
        )

        self.message_user(
            request,
            "Selected professionals have been moved to pending.",
        )


@admin.register(ProfessionalLocation)
class ProfessionalLocationAdmin(admin.ModelAdmin):

    list_display = (
        "professional",
        "location_type",
        "branch_name",
        "state",
        "local_government_area",
        "is_active",
    )

    list_filter = (
        "location_type",
        "state",
        "is_active",
    )

    search_fields = (
        "professional__display_name",
        "branch_name",
        "local_government_area__name",
        "state__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
