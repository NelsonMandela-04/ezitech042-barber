
from django.urls import path

from .views import (
    PublicServiceDetailView,
    PublicServiceListView,
    ProfessionalServiceDetailView,
    ProfessionalServiceListCreateView,
    ServiceCategoryListView,
)

urlpatterns = [
    path(
        "categories/",
        ServiceCategoryListView.as_view(),
        name="service-categories",
    ),

    path(
        "public/",
        PublicServiceListView.as_view(),
        name="public-services",
    ),

    path(
        "public/<int:pk>/",
        PublicServiceDetailView.as_view(),
        name="public-service-detail",
    ),

    path(
        "my-services/",
        ProfessionalServiceListCreateView.as_view(),
        name="my-services",
    ),

    path(
        "my-services/<int:pk>/",
        ProfessionalServiceDetailView.as_view(),
        name="my-service-detail",
    ),
]
