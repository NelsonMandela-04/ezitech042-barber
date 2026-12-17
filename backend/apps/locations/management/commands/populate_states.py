
from django.core.management.base import BaseCommand

from apps.locations.models import State


STATES = [
    ("Abia", "AB"),
    ("Adamawa", "AD"),
    ("Akwa Ibom", "AK"),
    ("Anambra", "AN"),
    ("Bauchi", "BA"),
    ("Bayelsa", "BY"),
    ("Benue", "BE"),
    ("Borno", "BO"),
    ("Cross River", "CR"),
    ("Delta", "DE"),
    ("Ebonyi", "EB"),
    ("Edo", "ED"),
    ("Ekiti", "EK"),
    ("Enugu", "EN"),
    ("Gombe", "GO"),
    ("Imo", "IM"),
    ("Jigawa", "JI"),
    ("Kaduna", "KD"),
    ("Kano", "KN"),
    ("Katsina", "KT"),
    ("Kebbi", "KE"),
    ("Kogi", "KO"),
    ("Kwara", "KW"),
    ("Lagos", "LA"),
    ("Nasarawa", "NA"),
    ("Niger", "NI"),
    ("Ogun", "OG"),
    ("Ondo", "ON"),
    ("Osun", "OS"),
    ("Oyo", "OY"),
    ("Plateau", "PL"),
    ("Rivers", "RI"),
    ("Sokoto", "SO"),
    ("Taraba", "TA"),
    ("Yobe", "YO"),
    ("Zamfara", "ZA"),
    ("Federal Capital Territory", "FC"),
]


class Command(BaseCommand):

    help = "Populate Nigeria's 36 states and FCT"

    def handle(self, *args, **options):

        for name, code in STATES:

            State.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully populated {len(STATES)} Nigerian states and FCT."
            )
        )
