from django.urls import path

from .views import (
    StateListView,
    LocalGovernmentAreaListView,
)


urlpatterns = [
    path(
        "states/",
        StateListView.as_view(),
        name="state-list",
    ),
    path(
        "lgas/",
        LocalGovernmentAreaListView.as_view(),
        name="lga-list",
    ),
]