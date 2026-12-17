
from rest_framework import serializers

from .models import State, LocalGovernmentArea


class StateSerializer(serializers.ModelSerializer):
    class Meta:
        model = State
        fields = [
            "id",
            "name",
            "code",
        ]


class LocalGovernmentAreaSerializer(serializers.ModelSerializer):
    state_name = serializers.CharField(
        source="state.name",
        read_only=True,
    )

    class Meta:
        model = LocalGovernmentArea
        fields = [
            "id",
            "name",
            "state",
            "state_name",
        ]
