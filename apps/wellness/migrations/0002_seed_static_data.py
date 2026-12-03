"""Seed static wellness data: 6 domains and 3 starter exercises.

TODO(team): crisis hotlines are intentionally NOT seeded here. Real numbers
must be verified from official sources first (see apps/safety/models.py).
"""

from django.db import migrations

DOMAINS = [
    ("Self-Esteem & Confidence", "Support for self-worth, self-image and confidence."),
    ("Anxiety & Stress", "Support for worry, tension and feeling overwhelmed."),
    ("Overthinking & Rumination", "Support for repetitive, hard-to-stop thoughts."),
    ("General Emotional Support", "General-purpose emotional support and listening."),
    ("Sleep Hygiene & Relaxation", "Support for winding down and healthier sleep habits."),
    ("Situational Support", "Support for a specific difficult situation or life event."),
]

EXERCISES = [
    {
        "domain": "Anxiety & Stress",
        "title": "Box Breathing",
        "category": "breathing",
        "duration_seconds": 240,
        "instructions": (
            "Sit comfortably and relax your shoulders. Breathe in through your nose "
            "for 4 seconds, hold for 4 seconds, breathe out slowly for 4 seconds, "
            "then hold for 4 seconds. Repeat for a few minutes."
        ),
    },
    {
        "domain": "Anxiety & Stress",
        "title": "5-4-3-2-1 Grounding",
        "category": "grounding",
        "duration_seconds": 180,
        "instructions": (
            "Slowly notice 5 things you can see, 4 things you can feel, "
            "3 things you can hear, 2 things you can smell and 1 thing you can taste. "
            "Take your time with each one."
        ),
    },
    {
        "domain": "Sleep Hygiene & Relaxation",
        "title": "Progressive Muscle Relaxation",
        "category": "relaxation",
        "duration_seconds": 300,
        "instructions": (
            "Starting at your feet and moving up to your face, tense each muscle "
            "group gently for about 5 seconds, then release and notice the "
            "difference. Breathe slowly throughout."
        ),
    },
]


def seed(apps, schema_editor):
    Domain = apps.get_model("wellness", "WellnessDomain")
    Exercise = apps.get_model("wellness", "WellnessExercise")
    for name, description in DOMAINS:
        Domain.objects.get_or_create(
            domain_name=name, defaults={"description": description}
        )
    for item in EXERCISES:
        domain = Domain.objects.get(domain_name=item["domain"])
        Exercise.objects.get_or_create(
            domain=domain,
            title=item["title"],
            defaults={
                "category": item["category"],
                "instructions": item["instructions"],
                "duration_seconds": item["duration_seconds"],
            },
        )


def unseed(apps, schema_editor):
    Domain = apps.get_model("wellness", "WellnessDomain")
    Exercise = apps.get_model("wellness", "WellnessExercise")
    Exercise.objects.filter(title__in=[e["title"] for e in EXERCISES]).delete()
    Domain.objects.filter(domain_name__in=[d[0] for d in DOMAINS]).delete()


class Migration(migrations.Migration):
    dependencies = [("wellness", "0001_initial")]

    operations = [migrations.RunPython(seed, unseed)]
