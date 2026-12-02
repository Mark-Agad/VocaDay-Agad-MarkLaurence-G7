from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


class User(AbstractUser):
    ADMIN = 'admin'
    MEMBER = 'member'
    ROLE_CHOICES = [(ADMIN, 'Admin'), (MEMBER, 'Member')]

    email = models.EmailField(unique=True)
    contact_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[RegexValidator(
            regex=r'^\+?[0-9][0-9 \-]{6,18}$',
            message='Enter a valid contact number (digits, spaces, hyphens, optional leading +; 7–20 characters).',
        )],
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=MEMBER)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.ADMIN
        super().save(*args, **kwargs)