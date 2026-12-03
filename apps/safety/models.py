from django.db import models

# TODO(team): no hotlines are seeded on purpose. Before launch, the team must
# verify real numbers per region from official sources and add them via the
# admin or a reviewed data migration. Do not copy numbers from memory.


class CrisisHotline(models.Model):
    region_code = models.CharField(max_length=20)
    organization_name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=30)
    availability_hours = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "crisis_hotlines"
        ordering = ["region_code", "organization_name"]
        indexes = [models.Index(fields=["region_code", "is_active"])]

    def __str__(self):
        return f"{self.organization_name} ({self.region_code})"
