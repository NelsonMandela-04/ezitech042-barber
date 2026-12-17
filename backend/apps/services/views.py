
from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.professionals.models import ProfessionalProfile

from .models import Service, ServiceCategory
from .serializers import (
    ServiceCategorySerializer,
    ServiceSerializer,
)


class ServiceCategoryListView(generics.ListAPIView):

    queryset = ServiceCategory.objects.filter(
        is_active=True
    )

    serializer_class = ServiceCategorySerializer

    permission_classes = [AllowAny]


class PublicServiceListView(generics.ListAPIView):

    serializer_class = ServiceSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):

        queryset = Service.objects.filter(
            is_active=True,
            professional__verification_status="APPROVED",
            professional__is_available=True,
        ).select_related(
            "category",
            "professional",
        )

        category = self.request.query_params.get("category")
        professional = self.request.query_params.get("professional")
        service_mode = self.request.query_params.get("service_mode")

        if category:
            queryset = queryset.filter(
                category__slug=category
            )

        if professional:
            queryset = queryset.filter(
                professional_id=professional
            )

        if service_mode:
            queryset = queryset.filter(
                service_mode__in=[service_mode.upper(), "BOTH"]
            )

        return queryset


class PublicServiceDetailView(generics.RetrieveAPIView):

    serializer_class = ServiceSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):

        return Service.objects.filter(
            is_active=True,
            professional__verification_status="APPROVED",
            professional__is_available=True,
        ).select_related(
            "category",
            "professional",
        )


class ProfessionalServiceListCreateView(generics.ListCreateAPIView):

    serializer_class = ServiceSerializer

    permission_classes = [IsAuthenticated]

    def get_professional(self):

        return get_object_or_404(
            ProfessionalProfile,
            user=self.request.user,
        )

    def get_queryset(self):

        return Service.objects.filter(
            professional=self.get_professional()
        ).select_related(
            "category",
            "professional",
        )

    def perform_create(self, serializer):

        professional = self.get_professional()

        if professional.verification_status != "APPROVED":

            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                "Your professional account must be approved before creating services."
            )

        serializer.save(professional=professional)


class ProfessionalServiceDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = ServiceSerializer

    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return Service.objects.filter(
            professional__user=self.request.user
        ).select_related(
            "category",
            "professional",
        )

    def perform_update(self, serializer):

        professional = self.get_object().professional

        if professional.verification_status != "APPROVED":

            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                "Your professional account must be approved before updating services."
            )

        serializer.save()

    def perform_destroy(self, instance):

        if instance.professional.verification_status != "APPROVED":

            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                "Your professional account must be approved before deleting services."
            )

        instance.delete()
