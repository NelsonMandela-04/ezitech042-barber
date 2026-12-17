
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.professionals.models import (
    ProfessionalProfile,
    ProfessionalBusiness,
    ProfessionalStaff,
    BusinessLocation,
)


class ServiceCategory(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
    )

    description = models.TextField(blank=True)

    image = models.ImageField(
        upload_to="service_categories/",
        blank=True,
        null=True,
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Service Categories"

    def __str__(self):
        return self.name


class Service(models.Model):

    SERVICE_MODES = [
        ("SALON", "At Salon or Shop"),
        ("HOME", "Home Service"),
        ("BOTH", "Both"),
    ]

    professional = models.ForeignKey(
        ProfessionalProfile,
        on_delete=models.CASCADE,
        related_name="services",
        null=True,
        blank=True,
    )

    business = models.ForeignKey(
        ProfessionalBusiness,
        on_delete=models.CASCADE,
        related_name="services",
        null=True,
        blank=True,
    )

    business_location = models.ForeignKey(
        BusinessLocation,
        on_delete=models.PROTECT,
        related_name="services",
        null=True,
        blank=True,
    )

    staff = models.ManyToManyField(
        ProfessionalStaff,
        related_name="services",
        blank=True,
    )

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.PROTECT,
        related_name="services",
    )

    name = models.CharField(max_length=150)

    description = models.TextField()

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    duration_minutes = models.PositiveSmallIntegerField()

    service_mode = models.CharField(
        max_length=20,
        choices=SERVICE_MODES,
        default="SALON",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        professional__isnull=False,
                        business__isnull=True,
                    )
                    | Q(
                        professional__isnull=True,
                        business__isnull=False,
                    )
                ),
                name="service_has_exactly_one_owner",
            ),
        ]

    def clean(self):
        super().clean()

        if self.professional_id and (
            self.business_location_id or self.pk and self.staff.exists()
        ):
            raise ValidationError(
                "Individual professional services cannot use business branches or staff."
            )

        if self.business_id and self.business_location_id:
            if self.business_location.business_id != self.business_id:
                raise ValidationError({
                    "business_location": (
                        "The selected branch does not belong to this business."
                    )
                })

        if self.business_id and self.pk:
            if self.staff.exclude(business_id=self.business_id).exists():
                raise ValidationError({
                    "staff": "All assigned staff must belong to this business."
                })

    def __str__(self):
        if self.business_id:
            return f"{self.name} - {self.business.business_name}"

        return f"{self.name} - {self.professional.display_name}"
