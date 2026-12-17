
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.locations.models import State, LocalGovernmentArea


class ProfessionalProfile(models.Model):

    ACCOUNT_TYPES = [
        ("INDIVIDUAL", "Individual Professional"),
        ("BUSINESS", "Registered Business"),
    ]

    PROFESSIONAL_TYPES = [
        ("BARBER", "Barber"),
        ("HAIRSTYLIST", "Hairstylist"),
        ("MAKEUP_ARTIST", "Makeup Artist"),
        ("NAIL_TECHNICIAN", "Nail Technician"),
        ("SKINCARE_SPECIALIST", "Skincare Specialist"),
        ("LASH_TECHNICIAN", "Lash Technician"),
        ("BROW_ARTIST", "Brow Artist"),
        ("MASSAGE_THERAPIST", "Massage Therapist"),
        ("SPA_THERAPIST", "Spa Therapist"),
        ("BEAUTY_THERAPIST", "Beauty Therapist"),
        ("OTHER", "Other"),
    ]

    SERVICE_MODES = [
        ("SALON", "At Salon or Shop"),
        ("HOME", "Home Service"),
        ("BOTH", "Both"),
    ]

    VERIFICATION_STATUS = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("CORRECTIONS_REQUESTED", "Corrections Requested"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="professional_profile",
    )

    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPES,
        default="INDIVIDUAL",
        db_index=True,
    )

    display_name = models.CharField(max_length=150)

    professional_type = models.CharField(
        max_length=50,
        choices=PROFESSIONAL_TYPES,
    )

    bio = models.TextField(blank=True)

    years_of_experience = models.PositiveSmallIntegerField(default=0)

    service_mode = models.CharField(
        max_length=20,
        choices=SERVICE_MODES,
        default="SALON",
    )

    verification_status = models.CharField(
        max_length=30,
        choices=VERIFICATION_STATUS,
        default="PENDING",
        db_index=True,
    )

    verification_notes = models.TextField(blank=True)

    is_available = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.verification_status != "APPROVED":
            self.is_available = False

            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"])
                kwargs["update_fields"].add("is_available")

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name} ({self.professional_type})"


class ProfessionalBusiness(models.Model):

    VERIFICATION_STATUS = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("CORRECTIONS_REQUESTED", "Corrections Requested"),
    ]

    owner = models.OneToOneField(
        ProfessionalProfile,
        on_delete=models.CASCADE,
        related_name="business",
        limit_choices_to={"account_type": "BUSINESS"},
    )

    business_name = models.CharField(max_length=180)

    description = models.TextField(blank=True)

    business_email = models.EmailField(blank=True)

    business_phone = models.CharField(max_length=20, blank=True)

    registration_number = models.CharField(
        max_length=100,
        blank=True,
    )

    logo = models.ImageField(
        upload_to="business_logos/",
        blank=True,
        null=True,
    )

    cover_image = models.ImageField(
        upload_to="business_covers/",
        blank=True,
        null=True,
    )

    verification_status = models.CharField(
        max_length=30,
        choices=VERIFICATION_STATUS,
        default="PENDING",
        db_index=True,
    )

    verification_notes = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["business_name"]

    def clean(self):
        if self.owner_id and self.owner.account_type != "BUSINESS":
            raise ValidationError({
                "owner": "The owner's account must be registered as a business account."
            })

    @property
    def is_bookable(self):
        return (
            self.is_active
            and self.verification_status == "APPROVED"
        )

    def __str__(self):
        return self.business_name


class ProfessionalStaff(models.Model):

    STAFF_ROLES = [
        ("MANAGER", "Manager"),
        ("BARBER", "Barber"),
        ("HAIRSTYLIST", "Hairstylist"),
        ("MAKEUP_ARTIST", "Makeup Artist"),
        ("NAIL_TECHNICIAN", "Nail Technician"),
        ("SKINCARE_SPECIALIST", "Skincare Specialist"),
        ("LASH_TECHNICIAN", "Lash Technician"),
        ("BROW_ARTIST", "Brow Artist"),
        ("MASSAGE_THERAPIST", "Massage Therapist"),
        ("SPA_THERAPIST", "Spa Therapist"),
        ("BEAUTY_THERAPIST", "Beauty Therapist"),
        ("OTHER", "Other"),
    ]

    business = models.ForeignKey(
        ProfessionalBusiness,
        on_delete=models.CASCADE,
        related_name="staff_members",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business_staff_memberships",
    )

    role = models.CharField(
        max_length=40,
        choices=STAFF_ROLES,
        default="OTHER",
    )

    job_title = models.CharField(max_length=100, blank=True)

    is_active = models.BooleanField(default=True)

    joined_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["joined_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["business", "user"],
                name="unique_user_per_professional_business",
            ),
        ]

    def clean(self):
        if (
            self.business_id
            and self.user_id
            and self.business.owner.user_id == self.user_id
        ):
            raise ValidationError({
                "user": "The business owner cannot be added as their own staff member."
            })

    def __str__(self):
        return f"{self.user.email} - {self.business.business_name}"


class BusinessLocation(models.Model):

    business = models.ForeignKey(
        ProfessionalBusiness,
        on_delete=models.CASCADE,
        related_name="locations",
    )

    branch_name = models.CharField(max_length=150)

    state = models.ForeignKey(
        State,
        on_delete=models.PROTECT,
        related_name="business_locations",
    )

    local_government_area = models.ForeignKey(
        LocalGovernmentArea,
        on_delete=models.PROTECT,
        related_name="business_locations",
    )

    street_address = models.CharField(max_length=255)

    phone_number = models.CharField(max_length=20, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["business__business_name", "branch_name"]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "business",
                    "state",
                    "local_government_area",
                    "branch_name",
                ],
                name="unique_business_branch_location",
            ),
        ]

    def clean(self):
        if (
            self.local_government_area_id
            and self.state_id
            and self.local_government_area.state_id != self.state_id
        ):
            raise ValidationError({
                "local_government_area": (
                    "The selected LGA does not belong to the selected state."
                )
            })

    def __str__(self):
        return (
            f"{self.business.business_name} - {self.branch_name}, "
            f"{self.local_government_area.name}, {self.state.name}"
        )


class ProfessionalLocation(models.Model):

    LOCATION_TYPES = [
        ("SALON", "Salon or Shop"),
        ("HOME_SERVICE", "Home Service Coverage"),
    ]

    professional = models.ForeignKey(
        ProfessionalProfile,
        on_delete=models.CASCADE,
        related_name="locations",
    )

    location_type = models.CharField(
        max_length=20,
        choices=LOCATION_TYPES,
    )

    branch_name = models.CharField(max_length=150, blank=True)

    state = models.ForeignKey(
        State,
        on_delete=models.PROTECT,
        related_name="professional_locations",
    )

    local_government_area = models.ForeignKey(
        LocalGovernmentArea,
        on_delete=models.PROTECT,
        related_name="professional_locations",
    )

    street_address = models.CharField(max_length=255, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = [
            "state__name",
            "local_government_area__name",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "professional",
                    "state",
                    "local_government_area",
                ],
                condition=Q(location_type="HOME_SERVICE"),
                name="unique_home_service_area_per_professional",
            ),
            models.UniqueConstraint(
                fields=[
                    "professional",
                    "state",
                    "local_government_area",
                    "branch_name",
                ],
                condition=Q(location_type="SALON"),
                name="unique_salon_branch_per_professional",
            ),
        ]

    def clean(self):
        if (
            self.local_government_area_id
            and self.state_id
            and self.local_government_area.state_id != self.state_id
        ):
            raise ValidationError({
                "local_government_area": (
                    "The selected LGA does not belong to the selected state."
                )
            })

    def __str__(self):
        return (
            f"{self.professional.display_name} - "
            f"{self.local_government_area.name}, "
            f"{self.state.name}"
        )


class ProfessionalVerificationEvent(models.Model):

    ACTION_CHOICES = [
        ("PENDING", "Moved to Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("CORRECTIONS_REQUESTED", "Corrections Requested"),
        ("RESUBMITTED", "Resubmitted for Review"),
    ]

    professional = models.ForeignKey(
        ProfessionalProfile,
        on_delete=models.CASCADE,
        related_name="verification_events",
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES,
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="professional_verification_actions",
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.professional.display_name} - "
            f"{self.action} - {self.created_at}"
        )


class BusinessVerificationEvent(models.Model):

    ACTION_CHOICES = [
        ("PENDING", "Moved to Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("CORRECTIONS_REQUESTED", "Corrections Requested"),
        ("RESUBMITTED", "Resubmitted for Review"),
    ]

    business = models.ForeignKey(
        ProfessionalBusiness,
        on_delete=models.CASCADE,
        related_name="verification_events",
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES,
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="business_verification_actions",
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.business.business_name} - "
            f"{self.action} - {self.created_at}"
        )


class ProfessionalPortfolio(models.Model):

    professional = models.ForeignKey(
        ProfessionalProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="portfolio_items",
    )

    business = models.ForeignKey(
        ProfessionalBusiness,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="portfolio_items",
    )

    image = models.ImageField(upload_to="professional_portfolio/")

    caption = models.CharField(max_length=200, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(professional__isnull=False, business__isnull=True)
                    | Q(professional__isnull=True, business__isnull=False)
                ),
                name="portfolio_has_exactly_one_owner",
            ),
        ]

    def __str__(self):
        if self.business_id:
            return f"{self.business.business_name} - Portfolio"

        return f"{self.professional.display_name} - Portfolio"
