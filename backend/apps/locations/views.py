from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import State, LocalGovernmentArea
from .serializers import (
    StateSerializer,
    LocalGovernmentAreaSerializer,
)


class StateListView(generics.ListAPIView):
    queryset = State.objects.filter(
        is_active=True
    )
    serializer_class = StateSerializer
    permission_classes = [AllowAny]


class LocalGovernmentAreaListView(generics.ListAPIView):
    serializer_class = LocalGovernmentAreaSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = LocalGovernmentArea.objects.filter(
            is_active=True,
            state__is_active=True,
        ).select_related("state")

        state_id = self.request.query_params.get("state")

        if state_id:
            queryset = queryset.filter(state_id=state_id)

        return queryset
