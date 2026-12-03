from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from .managers import UserManager

class User(AbstractBaseUser, PermissionsMixin):
    """AURA user (ERD table `users`). Login is by email."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Admin"

    full_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=255, unique=True)
    age = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(16), MaxValueValidator(120)]
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "age"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return self.email
