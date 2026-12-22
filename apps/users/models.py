from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """Кастомный пользователь: логин по email."""
    username = None
    email = models.EmailField(_("email address"), unique=True)
    is_email_verified = models.BooleanField(default=False)
    company = models.CharField(max_length=100, blank=True, null=True)
    position = models.CharField(max_length=100, blank=True, null=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self) -> str:
        return self.email


class Contact(models.Model):
    """Контакт пользователя: телефон (1) или адрес (до 5)."""
    class Type(models.TextChoices):
        PHONE = "phone", _("Телефон")
        ADDRESS = "address", _("Адрес")

    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name="contacts", verbose_name=_("Пользователь"),
    )
    type = models.CharField(max_length=20, choices=Type.choices, verbose_name=_("Тип"))
    value = models.CharField(max_length=255, verbose_name=_("Значение"))
    is_active = models.BooleanField(default=True, verbose_name=_("Активен"))

    class Meta:
        verbose_name = _("Контакт")
        verbose_name_plural = _("Контакты")
        constraints = [
            models.UniqueConstraint(
                fields=["user", "type", "value"],
                name="uniq_user_contact_value",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} — {self.type}: {self.value}"


class ConfirmEmailToken(models.Model):
    """Токен подтверждения email/сброса пароля."""
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="email_tokens",
    )
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    def is_expired(self) -> bool:
        return (timezone.now() - self.created_at).total_seconds() > 3 * 24 * 3600

    def __str__(self) -> str:
        return f"Token for {self.user.email}"