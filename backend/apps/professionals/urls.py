from django.urls import path

from .views import (
    ProfessionalProfileView,
    ProfessionalRegistrationView,
    ProfessionalLocationListCreateView,
    ProfessionalLocationDetailView,
    ProfessionalResubmissionView,
    PublicProfessionalListView,
    ProfessionalBusinessCreateView,
    ProfessionalBusinessProfileView,
    ProfessionalStaffListCreateView,
    ProfessionalStaffDetailView,
)


urlpatterns = [
    path(
        "apply/",
        ProfessionalRegistrationView.as_view(),
        name="professional-apply",
    ),
    path(
        "profile/",
        ProfessionalProfileView.as_view(),
        name="professional-profile",
    ),
    path(
        "locations/",
        ProfessionalLocationListCreateView.as_view(),
        name="professional-location-list-create",
    ),
    path(
        "locations/<int:pk>/",
        ProfessionalLocationDetailView.as_view(),
        name="professional-location-detail",
    ),
    path(
        "resubmit/",
        ProfessionalResubmissionView.as_view(),
        name="professional-resubmit",
    ),
    path(
        "public/",
        PublicProfessionalListView.as_view(),
        name="public-professional-list",
    ),
    path(
        "business/",
        ProfessionalBusinessCreateView.as_view(),
        name="professional-business-create",
    ),
    path(
        "business/profile/",
        ProfessionalBusinessProfileView.as_view(),
        name="professional-business-profile",
    ),

    path(
    "business/staff/",
    ProfessionalStaffListCreateView.as_view(),
    name="professional-business-staff-list-create",
    ),

    path(
    "business/staff/<int:pk>/",
    ProfessionalStaffDetailView.as_view(),
    name="professional-business-staff-detail",
   ),
]