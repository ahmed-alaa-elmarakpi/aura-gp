from django.conf import settings
from django.db import models

# NOTE: the pgvector `embedding` column is intentionally not added yet.


class KnowledgeResource(models.Model):
    domain = models.ForeignKey(
        "wellness.WellnessDomain",
        on_delete=models.CASCADE,
        related_name="knowledge_resources",
    )
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="knowledge_resources",
    )
    title = models.CharField(max_length=200)
    verified_source = models.CharField(max_length=255)
    content_text = models.TextField()
    vector_sync_status = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "knowledge_resources"
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["domain", "vector_sync_status"])]

    def __str__(self):
        return self.title
