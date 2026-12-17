
from django.db import models


class State(models.Model):

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    is_active = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class LocalGovernmentArea(models.Model):

    state = models.ForeignKey(
        State,
        on_delete=models.CASCADE,
        related_name="local_government_areas",
    )

    name = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["state", "name"],
                name="unique_lga_per_state",
            )
        ]

    def __str__(self):
        return f"{self.name}, {self.state.name}"


class City(models.Model):

    local_government_area = models.ForeignKey(
        LocalGovernmentArea,
        on_delete=models.CASCADE,
        related_name="cities",
    )

    name = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["local_government_area", "name"],
                name="unique_city_per_lga",
            )
        ]

    def __str__(self):
        return f"{self.name}, {self.local_government_area.name}"
