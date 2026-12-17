
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.locations.models import State, LocalGovernmentArea


class Command(BaseCommand):
    help = "Import Nigeria's 774 LGAs and FCT Area Councils"

    def handle(self, *args, **options):
        data_file = Path(settings.BASE_DIR) / "data" / "all-lga.json"

        if not data_file.exists():
            raise CommandError(f"Dataset not found: {data_file}")

        try:
            with data_file.open("r", encoding="utf-8") as file:
                records = json.load(file)
        except (json.JSONDecodeError, OSError) as error:
            raise CommandError(f"Could not read dataset: {error}")

        if not isinstance(records, list) or len(records) != 774:
            raise CommandError(
                f"Expected 774 records, received "
                f"{len(records) if isinstance(records, list) else 'invalid data'}."
            )

        states = {
            state.name: state
            for state in State.objects.all()
        }

        missing_states = set()
        seen = set()

        for record in records:
            try:
                state_name = record["parent"]["name"]["en"]
                lga_name = record["name"]["en"]
            except (KeyError, TypeError):
                raise CommandError(
                    "Dataset contains a record with an invalid structure."
                )

            if state_name not in states:
                missing_states.add(state_name)

            key = (state_name, lga_name)

            if key in seen:
                raise CommandError(
                    f"Duplicate LGA record found: {state_name} - {lga_name}"
                )

            seen.add(key)

        if missing_states:
            raise CommandError(
                "These parent locations are missing from the database: "
                + ", ".join(sorted(missing_states))
            )

        created_count = 0
        updated_count = 0

        with transaction.atomic():
            for record in records:
                state_name = record["parent"]["name"]["en"]
                lga_name = record["name"]["en"]

                _, created = LocalGovernmentArea.objects.update_or_create(
                    state=states[state_name],
                    name=lga_name,
                    defaults={"is_active": True},
                )

                if created:
                    created_count += 1
                else:
                    updated_count += 1

        total = LocalGovernmentArea.objects.count()
        active = LocalGovernmentArea.objects.filter(
            is_active=True
        ).count()

        self.stdout.write(
            self.style.SUCCESS(
                f"Import completed successfully.\n"
                f"New records: {created_count}\n"
                f"Updated records: {updated_count}\n"
                f"Total administrative areas: {total}\n"
                f"Active administrative areas: {active}"
            )
        )
