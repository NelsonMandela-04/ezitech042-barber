
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    ProfessionalProfile,
    ProfessionalLocation,
    ProfessionalBusiness,
    ProfessionalStaff,
)

User = get_user_model()

class ProfessionalRegistrationSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfessionalProfile

        fields = [
    "id",
    "account_type",
    "display_name",
    "professional_type",
    "bio",
    "years_of_experience",
    "service_mode",
    "verification_status",
    "verification_notes",
    "is_available",
    "created_at",
    "updated_at",
]
        read_only_fields = [
            "id",
            "verification_status",
            "created_at",
            "account_type",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        if request and ProfessionalProfile.objects.filter(
            user=request.user
        ).exists():
            raise serializers.ValidationError(
                "You already have a professional profile."
            )

        return attrs


class ProfessionalProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfessionalProfile

        fields = [
            "id",
            "account_type",
            "display_name",
            "professional_type",
            "bio",
            "years_of_experience",
            "service_mode",
            "verification_status",
            "verification_notes",
            "is_available",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "account_type",
            "verification_status",
            "verification_notes",
            "is_available",
            "created_at",
            "updated_at",
        ]

    def get_fields(self):
        fields = super().get_fields()

        if (
            self.instance
            and self.instance.verification_status != "CORRECTIONS_REQUESTED"
        ):
            fields["professional_type"].read_only = True

        return fields


class ProfessionalLocationSerializer(serializers.ModelSerializer):

    professional = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    professional_name = serializers.CharField(
        source="professional.display_name",
        read_only=True,
    )

    state_name = serializers.CharField(
        source="state.name",
        read_only=True,
    )

    local_government_area_name = serializers.CharField(
        source="local_government_area.name",
        read_only=True,
    )

    class Meta:
        model = ProfessionalLocation

        fields = [
            "id",
            "professional",
            "professional_name",
            "location_type",
            "branch_name",
            "state",
            "state_name",
            "local_government_area",
            "local_government_area_name",
            "street_address",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "professional",
            "professional_name",
            "state_name",
            "local_government_area_name",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        professional = self.context["professional"]

        state = attrs.get(
            "state",
            self.instance.state if self.instance else None,
        )

        lga = attrs.get(
            "local_government_area",
            self.instance.local_government_area if self.instance else None,
        )

        location_type = attrs.get(
            "location_type",
            self.instance.location_type if self.instance else None,
        )

        branch_name = attrs.get(
            "branch_name",
            self.instance.branch_name if self.instance else "",
        )

        if state and not state.is_active:
            raise serializers.ValidationError({
                "state": "This state is currently unavailable."
            })

        if lga and not lga.is_active:
            raise serializers.ValidationError({
                "local_government_area": (
                    "This LGA or Area Council is currently unavailable."
                )
            })

        if state and lga and lga.state_id != state.id:
            raise serializers.ValidationError({
                "local_government_area": (
                    "The selected LGA does not belong to the selected state."
                )
            })

        if professional.service_mode == "SALON":
            if location_type == "HOME_SERVICE":
                raise serializers.ValidationError({
                    "location_type": (
                        "Your service mode does not allow home-service coverage."
                    )
                })

        elif professional.service_mode == "HOME":
            if location_type == "SALON":
                raise serializers.ValidationError({
                    "location_type": (
                        "Your service mode does not allow salon or shop locations."
                    )
                })

        if location_type == "SALON":
            street_address = attrs.get(
                "street_address",
                self.instance.street_address if self.instance else "",
            )

            if not street_address.strip():
                raise serializers.ValidationError({
                    "street_address": (
                        "Enter the street address of your salon or shop."
                    )
                })

        if state and lga and location_type:

            duplicates = ProfessionalLocation.objects.filter(
                professional=professional,
                state=state,
                local_government_area=lga,
                location_type=location_type,
            )

            if self.instance:
                duplicates = duplicates.exclude(
                    pk=self.instance.pk
                )

            if location_type == "HOME_SERVICE" and duplicates.exists():
                raise serializers.ValidationError({
                    "local_government_area": (
                        "You have already registered home-service coverage "
                        "in this LGA."
                    )
                })

            if location_type == "SALON":
                duplicate_branch = duplicates.filter(
                    branch_name=branch_name
                )

                if duplicate_branch.exists():
                    raise serializers.ValidationError({
                        "branch_name": (
                            "You have already registered a salon branch "
                            "with this name in this LGA."
                        )
                    })

        return attrs


class PublicProfessionalSerializer(serializers.ModelSerializer):

    locations = serializers.SerializerMethodField()

    class Meta:
        model = ProfessionalProfile

        fields = [
            "id",
            "display_name",
            "professional_type",
            "bio",
            "years_of_experience",
            "service_mode",
            "is_available",
            "locations",
        ]

    def get_locations(self, obj):

        request = self.context.get("request")

        locations = obj.locations.filter(
            is_active=True,
            state__is_active=True,
            local_government_area__is_active=True,
        ).select_related(
            "state",
            "local_government_area",
        )

        if request:
            params = request.query_params

            service_mode = params.get(
                "service_mode",
                "",
            ).strip().upper()

            if service_mode == "SALON":
                locations = locations.filter(
                    location_type="SALON"
                )

            elif service_mode == "HOME":
                locations = locations.filter(
                    location_type="HOME_SERVICE"
                )

            state_id = params.get("state")

            if state_id:
                locations = locations.filter(
                    state_id=state_id
                )

            lga_id = params.get("local_government_area")

            if lga_id:
                locations = locations.filter(
                    local_government_area_id=lga_id
                )

        return [
            {
                "id": location.id,
                "location_type": location.location_type,
                "branch_name": (
                    location.branch_name
                    if location.location_type == "SALON"
                    else ""
                ),
                "state": location.state.name,
                "local_government_area": (
                    location.local_government_area.name
                ),
            }
            for location in locations
        ]


class ProfessionalResubmissionSerializer(serializers.Serializer):

    notes = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate(self, attrs):

        professional = self.context["professional"]

        if professional.verification_status != "CORRECTIONS_REQUESTED":
            raise serializers.ValidationError(
                "Your application cannot be resubmitted because corrections have not been requested."
            )

        if not attrs.get("notes", "").strip():
            raise serializers.ValidationError({
                "notes": (
                    "Explain the corrections you have made before resubmitting."
                )
            })

        return attrs



class ProfessionalBusinessSerializer(serializers.ModelSerializer):

    owner_name = serializers.CharField(
        source="owner.display_name",
        read_only=True,
    )

    class Meta:
        model = ProfessionalBusiness

        fields = [
            "id",
            "owner",
            "owner_name",
            "business_name",
            "description",
            "business_email",
            "business_phone",
            "registration_number",
            "logo",
            "cover_image",
            "verification_status",
            "verification_notes",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "owner",
            "owner_name",
            "verification_status",
            "verification_notes",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def validate_logo(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Business logo cannot exceed 5 MB."
            )

        return value

    def validate_cover_image(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Business cover image cannot exceed 5 MB."
            )

        return value


class ProfessionalStaffSerializer(serializers.ModelSerializer):

    user_email = serializers.EmailField(
        write_only=True,
        required=True,
    )

    email = serializers.EmailField(
        source="user.email",
        read_only=True,
    )

    first_name = serializers.CharField(
        source="user.first_name",
        read_only=True,
    )

    last_name = serializers.CharField(
        source="user.last_name",
        read_only=True,
    )

    class Meta:
        model = ProfessionalStaff

        fields = [
            "id",
            "user_email",
            "email",
            "first_name",
            "last_name",
            "role",
            "job_title",
            "is_active",
            "joined_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "joined_at",
            "updated_at",
        ]

    def validate_user_email(self, value):

        email = value.strip().lower()

        owner = self.context["business"].owner

        if owner.user.email.lower() == email:
            raise serializers.ValidationError(
                "The business owner cannot be added as their own staff member."
            )

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()

        if not user:
            raise serializers.ValidationError(
                "No active registered Ezitech042 account was found with this email."
            )

        if self.instance:
            raise serializers.ValidationError(
                "A staff member's account cannot be changed."
            )

        business = self.context["business"]

        if ProfessionalStaff.objects.filter(
           business=business,
           user=user,
        ).exists():
            raise serializers.ValidationError(
                "This user is already registered as staff in your business."
            )

        return user

    def create(self, validated_data):

        user = validated_data.pop("user_email")

        business = self.context["business"]

        return ProfessionalStaff.objects.create(
            business=business,
            user=user,
            **validated_data,
        )

    def validate(self, attrs):

        if self.instance and "user_email" in attrs:
            raise serializers.ValidationError({
                "user_email": "You cannot change a staff member's account."
            })

        return attrs