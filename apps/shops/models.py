from django.db import models
from django.utils.translation import gettext_lazy as _


class Shop(models.Model):
    """Магазин/поставщик."""
    name = models.CharField(max_length=255, verbose_name=_("Название"))
    url = models.URLField(blank=True, null=True, verbose_name=_("URL файла импорта"))
    filename = models.CharField(max_length=255, blank=True, null=True, verbose_name=_("Имя файла импорта"))
    is_active = models.BooleanField(default=True, verbose_name=_("Приём заказов"))

    class Meta:
        verbose_name = _("Магазин")
        verbose_name_plural = _("Магазины")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name