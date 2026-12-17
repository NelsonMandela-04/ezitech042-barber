from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.locations.models import State, LocalGovernmentArea

from .models import (
    ProfessionalProfile,
    ProfessionalBusiness,
    ProfessionalLocation,
    ProfessionalStaff,
    ProfessionalVerificationEvent,
    BusinessVerificationEvent,
)

from .serializers import (
    ProfessionalProfileSerializer,
    ProfessionalRegistrationSerializer,
    ProfessionalLocationSerializer,
    ProfessionalResubmissionSerializer,
    PublicProfessionalSerializer,
    ProfessionalBusinessSerializer,
     ProfessionalStaffSerializer,
)

class ProfessionalRegistrationView(generics.CreateAPIView):

    queryset = ProfessionalProfile.objects.all()
    serializer_class = ProfessionalRegistrationSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ProfessionalProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = ProfessionalProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return get_object_or_404(
            ProfessionalProfile,
            user=self.request.user,
        )

    def perform_update(self, serializer):
        professional = self.get_object()

        if professional.verification_status != "CORRECTIONS_REQUESTED":
            raise ValidationError(
                "Your profile can only be edited when corrections have been requested."
            )

        serializer.save()


class ProfessionalLocationListCreateView(generics.ListCreateAPIView):

    serializer_class = ProfessionalLocationSerializer
    permission_classes = [IsAuthenticated]

    def get_professional(self):
        return get_object_or_404(
            ProfessionalProfile,
            user=self.request.user,
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["professional"] = self.get_professional()
        return context

    def get_queryset(self):
        return ProfessionalLocation.objects.filter(
            professional__user=self.request.user
        ).select_related(
            "professional",
            "state",
            "local_government_area",
        )

    def perform_create(self, serializer):
        professional = self.get_professional()

        if professional.verification_status == "CORRECTIONS_REQUESTED":
            serializer.save(professional=professional)
            return

        if professional.verification_status == "PENDING":
            latest_event = professional.verification_events.order_by(
                "-created_at",
                "-pk",
            ).first()

            if latest_event is None:
                serializer.save(professional=professional)
                return

        raise ValidationError(
            "Locations can only be added during initial registration or when corrections have been requested."
        )


class ProfessionalLocationDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = ProfessionalLocationSerializer
    permission_classes = [IsAuthenticated]

    def get_professional(self):
        return get_object_or_404(
            ProfessionalProfile,
            user=self.request.user,
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["professional"] = self.get_professional()
        return context

    def get_queryset(self):
        return ProfessionalLocation.objects.filter(
            professional__user=self.request.user
        ).select_related(
            "professional",
            "state",
            "local_government_area",
        )

    def update(self, request, *args, **kwargs):
        professional = self.get_professional()

        if professional.verification_status != "CORRECTIONS_REQUESTED":
            raise ValidationError(
                "Locations can only be edited when corrections have been requested."
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        professional = self.get_professional()

        if professional.verification_status != "CORRECTIONS_REQUESTED":
            raise ValidationError(
                "Locations can only be deleted when corrections have been requested."
            )

        return super().destroy(request, *args, **kwargs)


class ProfessionalResubmissionView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        with transaction.atomic():

            professional = get_object_or_404(
                ProfessionalProfile.objects.select_for_update(),
                user=request.user,
            )

            serializer = ProfessionalResubmissionSerializer(
                data=request.data,
                context={
                    "professional": professional,
                },
            )

            serializer.is_valid(raise_exception=True)

            if professional.verification_status != "CORRECTIONS_REQUESTED":
                raise ValidationError(
                    "Only applications with requested corrections can be resubmitted."
                )

            professional.verification_status = "PENDING"
            professional.is_available = False

            professional.save(
                update_fields=[
                    "verification_status",
                    "is_available",
                    "updated_at",
                ]
            )

            ProfessionalVerificationEvent.objects.create(
                professional=professional,
                action="RESUBMITTED",
                performed_by=request.user,
                notes=serializer.validated_data["notes"],
            )

        return Response(
            {
                "message": "Your application has been resubmitted for verification.",
                "verification_status": professional.verification_status,
                "is_available": professional.is_available,
            },
            status=status.HTTP_200_OK,
        )


class PublicProfessionalListView(generics.ListAPIView):

    serializer_class = PublicProfessionalSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):

        queryset = ProfessionalProfile.objects.filter(
            verification_status="APPROVED",
            is_available=True,
            locations__is_active=True,
            locations__state__is_active=True,
            locations__local_government_area__is_active=True,
        )

        params = self.request.query_params

        professional_type = params.get("professional_type")

        if professional_type:
            professional_type = professional_type.strip().upper()

            valid_types = dict(
                ProfessionalProfile._meta
                .get_field("professional_type")
                .choices
            )

            if professional_type not in valid_types:
                raise ValidationError({
                    "professional_type": "Invalid professional type."
                })

            queryset = queryset.filter(
                professional_type=professional_type
            )

        service_mode = params.get("service_mode")

        if service_mode:
            service_mode = service_mode.strip().upper()

            if service_mode not in ["SALON", "HOME", "BOTH"]:
                raise ValidationError({
                    "service_mode": "Use SALON, HOME, or BOTH."
                })

            if service_mode == "SALON":
                queryset = queryset.filter(
                    service_mode__in=["SALON", "BOTH"],
                    locations__location_type="SALON",
                )

            elif service_mode == "HOME":
                queryset = queryset.filter(
                    service_mode__in=["HOME", "BOTH"],
                    locations__location_type="HOME_SERVICE",
                )

            else:
                queryset = queryset.filter(
                    service_mode="BOTH"
                )

        state_id = params.get("state")

        if state_id:
            if not state_id.isdigit():
                raise ValidationError({
                    "state": "State must be a valid numeric ID."
                })

            if not State.objects.filter(
                pk=state_id,
                is_active=True,
            ).exists():
                raise ValidationError({
                    "state": "The selected state does not exist or is inactive."
                })

            queryset = queryset.filter(
                locations__state_id=state_id
            )

        lga_id = params.get("local_government_area")

        if lga_id:
            if not lga_id.isdigit():
                raise ValidationError({
                    "local_government_area": "LGA must be a valid numeric ID."
                })

            lga = LocalGovernmentArea.objects.filter(
                pk=lga_id,
                is_active=True,
                state__is_active=True,
            ).first()

            if not lga:
                raise ValidationError({
                    "local_government_area": (
                        "The selected LGA does not exist or is inactive."
                    )
                })

            if state_id and str(lga.state_id) != state_id:
                raise ValidationError({
                    "local_government_area": (
                        "The selected LGA does not belong to the selected state."
                    )
                })

            queryset = queryset.filter(
                locations__local_government_area_id=lga_id
            )

        return queryset.distinct().order_by("-created_at")


class ProfessionalBusinessCreateView(generics.CreateAPIView):
    serializer_class = ProfessionalBusinessSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        with transaction.atomic():
            professional = get_object_or_404(
                ProfessionalProfile.objects.select_for_update(),
                user=self.request.user,
            )

            if professional.account_type != "BUSINESS":
                raise ValidationError(
                    "Your professional account must be registered as a business account."
                )

            if hasattr(professional, "business"):
                raise ValidationError(
                    "You have already registered a business."
                )

            business = serializer.save(
                owner=professional,
                verification_status="PENDING",
                is_active=True,
            )

            BusinessVerificationEvent.objects.create(
                business=business,
                action="PENDING",
                performed_by=self.request.user,
                notes="Business registration submitted for verification.",
            )


class ProfessionalBusinessProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfessionalBusinessSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return get_object_or_404(
            ProfessionalBusiness.objects.select_related(
                "owner",
                "owner__user",
            ),
            owner__user=self.request.user,
        )

    def update(self, request, *args, **kwargs):
        business = self.get_object()

        if business.verification_status != "CORRECTIONS_REQUESTED":
            raise ValidationError(
                "Your business profile can only be edited when corrections have been requested."
            )

        return super().update(request, *args, **kwargs)


class BusinessOwnerRequiredMixin:

    def get_business(self):
        return get_object_or_404(
            ProfessionalBusiness.objects.select_related(
                "owner",
                "owner__user",
            ),
            owner__user=self.request.user,
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["business"] = self.get_business()
        return context


class ProfessionalStaffListCreateView(
    BusinessOwnerRequiredMixin,
    generics.ListCreateAPIView,
):

    serializer_class = ProfessionalStaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ProfessionalStaff.objects.filter(
            business__owner__user=self.request.user,
        ).select_related(
            "business",
            "user",
        )

    def perform_create(self, serializer):
        with transaction.atomic():
            self.get_business()
            serializer.save()


class ProfessionalStaffDetailView(
    BusinessOwnerRequiredMixin,
    generics.RetrieveUpdateAPIView,
):

    serializer_class = ProfessionalStaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ProfessionalStaff.objects.filter(
            business__owner__user=self.request.user,
        ).select_related(
            "business",
            "user",
        )