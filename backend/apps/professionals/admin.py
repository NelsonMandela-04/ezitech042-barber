
from django.contrib import admin, messages
from django.db import transaction

from .models import (
    ProfessionalProfile,
    ProfessionalBusiness,
    ProfessionalStaff,
    BusinessLocation,
    ProfessionalLocation,
    ProfessionalVerificationEvent,
    BusinessVerificationEvent,
    ProfessionalPortfolio,
)


class ProfessionalLocationInline(admin.TabularInline):
    model = ProfessionalLocation
    extra = 0
    can_delete = False
    show_change_link = True

    fields = (
        "location_type",
        "branch_name",
        "state",
        "local_government_area",
        "street_address",
        "is_active",
        "created_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ProfessionalVerificationEventInline(admin.TabularInline):
    model = ProfessionalVerificationEvent
    extra = 0
    can_delete = False
    max_num = 0
    ordering = ("-created_at",)
    verbose_name = "Verification History"
    verbose_name_plural = "Professional Verification History"

    fields = (
        "action",
        "performed_by",
        "notes",
        "created_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class BusinessVerificationEventInline(admin.TabularInline):
    model = BusinessVerificationEvent
    extra = 0
    can_delete = False
    max_num = 0
    ordering = ("-created_at",)
    verbose_name = "Verification History"
    verbose_name_plural = "Business Verification History"

    fields = (
        "action",
        "performed_by",
        "notes",
        "created_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class BusinessLocationInline(admin.TabularInline):
    model = BusinessLocation
    extra = 0
    show_change_link = True

    fields = (
        "branch_name",
        "state",
        "local_government_area",
        "street_address",
        "phone_number",
        "is_active",
    )


class ProfessionalStaffInline(admin.TabularInline):
    model = ProfessionalStaff
    extra = 0
    show_change_link = True

    fields = (
        "user",
        "role",
        "job_title",
        "is_active",
        "joined_at",
    )

    readonly_fields = ("joined_at",)


class ProfessionalPortfolioInline(admin.TabularInline):
    model = ProfessionalPortfolio
    extra = 0
    fields = (
        "image",
        "caption",
        "is_active",
        "created_at",
    )
    readonly_fields = ("created_at",)


@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "user",
        "account_type",
        "professional_type",
        "service_mode",
        "verification_status",
        "is_available",
        "created_at",
    )

    list_filter = (
        "account_type",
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

    inlines = [
        ProfessionalLocationInline,
        ProfessionalVerificationEventInline,
    ]

    actions = [
        "approve_professionals",
        "reject_professionals",
        "request_professional_corrections",
        "mark_pending",
    ]

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))

        if obj:
            readonly.extend([
                "user",
                "account_type",
                "verification_status",
                "is_available",
            ])

        return readonly

    def has_delete_permission(self, request, obj=None):
        return False

    def record_verification_event(self, professional, action, request):
        ProfessionalVerificationEvent.objects.create(
            professional=professional,
            action=action,
            performed_by=request.user,
            notes=professional.verification_notes,
        )

    def require_verification_notes(self, request, professionals):
        missing_notes = [
            professional
            for professional in professionals
            if not (professional.verification_notes or "").strip()
        ]

        if missing_notes:
            self.message_user(
                request,
                "Enter verification notes for every selected professional before using this action.",
                level=messages.ERROR,
            )
            return False

        return True

    def apply_verification_action(
        self,
        request,
        queryset,
        status,
        action,
        require_notes=False,
        compare_notes=False,
        disable_availability=False,
    ):
        professional_ids = list(queryset.values_list("pk", flat=True))

        if require_notes:
            professionals = list(
                ProfessionalProfile.objects.filter(pk__in=professional_ids)
            )

            if not self.require_verification_notes(request, professionals):
                return

        updated_count = 0
        skipped_count = 0

        with transaction.atomic():
            for professional_id in professional_ids:
                professional = (
                    ProfessionalProfile.objects
                    .select_for_update()
                    .get(pk=professional_id)
                )

                latest_event = (
                    professional.verification_events
                    .order_by("-created_at", "-pk")
                    .first()
                )

                same_action = (
                    professional.verification_status == status
                    and latest_event is not None
                    and latest_event.action == action
                )

                same_notes = (
                    latest_event is not None
                    and latest_event.notes == professional.verification_notes
                )

                if same_action and (not compare_notes or same_notes):
                    skipped_count += 1
                    continue

                professional.verification_status = status

                update_fields = [
                    "verification_status",
                    "updated_at",
                ]

                if disable_availability:
                    professional.is_available = False
                    update_fields.append("is_available")

                professional.save(update_fields=update_fields)

                self.record_verification_event(
                    professional,
                    action,
                    request,
                )

                updated_count += 1

        message = (
            f"{updated_count} professional(s) updated and recorded. "
            f"{skipped_count} duplicate action(s) skipped."
        )

        level = messages.SUCCESS if updated_count else messages.INFO

        self.message_user(request, message, level=level)

    @admin.action(description="Approve selected professionals")
    def approve_professionals(self, request, queryset):
        self.apply_verification_action(
            request=request,
            queryset=queryset,
            status="APPROVED",
            action="APPROVED",
        )

    @admin.action(description="Reject selected professionals")
    def reject_professionals(self, request, queryset):
        self.apply_verification_action(
            request=request,
            queryset=queryset,
            status="REJECTED",
            action="REJECTED",
            require_notes=True,
            compare_notes=True,
            disable_availability=True,
        )

    @admin.action(description="Request corrections from selected professionals")
    def request_professional_corrections(self, request, queryset):
        self.apply_verification_action(
            request=request,
            queryset=queryset,
            status="CORRECTIONS_REQUESTED",
            action="CORRECTIONS_REQUESTED",
            require_notes=True,
            compare_notes=True,
            disable_availability=True,
        )

    @admin.action(description="Move selected professionals to pending")
    def mark_pending(self, request, queryset):
        self.apply_verification_action(
            request=request,
            queryset=queryset,
            status="PENDING",
            action="PENDING",
            disable_availability=True,
        )


@admin.register(ProfessionalBusiness)
class ProfessionalBusinessAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "owner",
        "business_email",
        "business_phone",
        "verification_status",
        "is_active",
        "created_at",
    )

    list_filter = (
        "verification_status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "business_name",
        "business_email",
        "business_phone",
        "registration_number",
        "owner__display_name",
        "owner__user__email",
    )

    readonly_fields = (
        "owner",
        "created_at",
        "updated_at",
    )

    inlines = [
        BusinessLocationInline,
        ProfessionalStaffInline,
        ProfessionalPortfolioInline,
        BusinessVerificationEventInline,
    ]

    actions = [
        "approve_businesses",
        "reject_businesses",
        "request_business_corrections",
        "mark_businesses_pending",
    ]

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))

        if obj:
            readonly.extend([
                "verification_status",
                "is_active",
            ])

        return readonly

    def has_delete_permission(self, request, obj=None):
        return False

    def require_business_notes(self, request, businesses):
        missing_notes = [
            business
            for business in businesses
            if not (business.verification_notes or "").strip()
        ]

        if missing_notes:
            self.message_user(
                request,
                "Enter verification notes for every selected business before using this action.",
                level=messages.ERROR,
            )
            return False

        return True

    def apply_business_verification_action(
        self,
        request,
        queryset,
        status,
        action,
        require_notes=False,
        compare_notes=False,
        disable_business=False,
    ):
        business_ids = list(queryset.values_list("pk", flat=True))

        if require_notes:
            businesses = list(
                ProfessionalBusiness.objects.filter(pk__in=business_ids)
            )

            if not self.require_business_notes(request, businesses):
                return

        updated_count = 0
        skipped_count = 0

        with transaction.atomic():
            for business_id in business_ids:
                business = (
                    ProfessionalBusiness.objects
                    .select_for_update()
                    .get(pk=business_id)
                )

                latest_event = (
                    business.verification_events
                    .order_by("-created_at", "-pk")
                    .first()
                )

                same_action = (
                    business.verification_status == status
                    and latest_event is not None
                    and latest_event.action == action
                )

                same_notes = (
                    latest_event is not None
                    and latest_event.notes == business.verification_notes
                )

                if same_action and (not compare_notes or same_notes):
                    skipped_count += 1
                    continue

                business.verification_status = status

                update_fields = [
                    "verification_status",
                    "updated_at",
                ]

                if disable_business:
                    business.is_active = False
                    update_fields.append("is_active")

                business.save(update_fields=update_fields)

                BusinessVerificationEvent.objects.create(
                    business=business,
                    action=action,
                    performed_by=request.user,
                    notes=business.verification_notes,
                )

                updated_count += 1

        message = (
            f"{updated_count} business(es) updated and recorded. "
            f"{skipped_count} duplicate action(s) skipped."
        )

        level = messages.SUCCESS if updated_count else messages.INFO

        self.message_user(request, message, level=level)

    @admin.action(description="Approve selected businesses")
    def approve_businesses(self, request, queryset):
        self.apply_business_verification_action(
            request=request,
            queryset=queryset,
            status="APPROVED",
            action="APPROVED",
        )

    @admin.action(description="Reject selected businesses")
    def reject_businesses(self, request, queryset):
        self.apply_business_verification_action(
            request=request,
            queryset=queryset,
            status="REJECTED",
            action="REJECTED",
            require_notes=True,
            compare_notes=True,
            disable_business=True,
        )

    @admin.action(description="Request corrections from selected businesses")
    def request_business_corrections(self, request, queryset):
        self.apply_business_verification_action(
            request=request,
            queryset=queryset,
            status="CORRECTIONS_REQUESTED",
            action="CORRECTIONS_REQUESTED",
            require_notes=True,
            compare_notes=True,
            disable_business=True,
        )

    @admin.action(description="Move selected businesses to pending")
    def mark_businesses_pending(self, request, queryset):
        self.apply_business_verification_action(
            request=request,
            queryset=queryset,
            status="PENDING",
            action="PENDING",
            disable_business=True,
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

    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in self.model._meta.fields)

    def has_view_permission(self, request, obj=None):
        return True

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BusinessLocation)
class BusinessLocationAdmin(admin.ModelAdmin):
    list_display = (
        "business",
        "branch_name",
        "state",
        "local_government_area",
        "phone_number",
        "is_active",
    )

    list_filter = (
        "state",
        "is_active",
    )

    search_fields = (
        "business__business_name",
        "branch_name",
        "local_government_area__name",
        "state__name",
    )


@admin.register(ProfessionalStaff)
class ProfessionalStaffAdmin(admin.ModelAdmin):
    list_display = (
        "business",
        "user",
        "role",
        "job_title",
        "is_active",
        "joined_at",
    )

    list_filter = (
        "role",
        "is_active",
    )

    search_fields = (
        "business__business_name",
        "user__email",
        "user__first_name",
        "user__last_name",
    )


@admin.register(ProfessionalPortfolio)
class ProfessionalPortfolioAdmin(admin.ModelAdmin):
    list_display = (
        "professional",
        "business",
        "caption",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "professional__display_name",
        "business__business_name",
        "caption",
    )


@admin.register(ProfessionalVerificationEvent)
class ProfessionalVerificationEventAdmin(admin.ModelAdmin):
    list_display = (
        "professional",
        "action",
        "performed_by",
        "created_at",
    )

    list_filter = (
        "action",
        "created_at",
    )

    search_fields = (
        "professional__display_name",
        "professional__user__email",
        "performed_by__email",
        "notes",
    )

    readonly_fields = (
        "professional",
        "action",
        "performed_by",
        "notes",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BusinessVerificationEvent)
class BusinessVerificationEventAdmin(admin.ModelAdmin):
    list_display = (
        "business",
        "action",
        "performed_by",
        "created_at",
    )

    list_filter = (
        "action",
        "created_at",
    )

    search_fields = (
        "business__business_name",
        "business__owner__user__email",
        "performed_by__email",
        "notes",
    )

    readonly_fields = (
        "business",
        "action",
        "performed_by",
        "notes",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
