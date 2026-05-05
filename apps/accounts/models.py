from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        USER = "user", "User"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
    company = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "accounts_user"

    def __str__(self):
        return f"{self.username} ({self.role})"
