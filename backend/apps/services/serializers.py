from rest_framework import serializers

from .models import Service, ServiceCategory


class ServiceCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceCategory

        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
        ]


class ServiceSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    professional_name = serializers.CharField(
        source="professional.display_name",
        read_only=True,
    )

    class Meta:
        model = Service

        fields = [
            "id",
            "professional",
            "professional_name",
            "category",
            "category_name",
            "name",
            "description",
            "price",
            "duration_minutes",
            "service_mode",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "professional",
            "professional_name",
            "category_name",
            "created_at",
            "updated_at",
        ]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Service price must be greater than zero."
            )

        return value

    def validate_duration_minutes(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Service duration must be greater than zero."
            )

        return value

    def validate(self, attrs):
        request = self.context.get("request")

        if request and request.method == "POST":
            professional = getattr(
                request.user,
                "professional_profile",
                None,
            )

            if not professional:
                raise serializers.ValidationError(
                    "You must register as a professional first."
                )

            if professional.verification_status != "APPROVED":
                raise serializers.ValidationError(
                    "Your professional account must be approved before creating services."
                )

        return attrs