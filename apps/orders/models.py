from django.db import models
from django.utils.translation import gettext_lazy as _


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", _("Новый")
        CONFIRMED = "confirmed", _("Подтверждён")
        ASSEMBLED = "assembled", _("Собран")
        SENT = "sent", _("Отправлен")
        DELIVERED = "delivered", _("Доставлен")
        CANCELED = "canceled", _("Отменён")

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE,
        related_name="orders", verbose_name=_("Пользователь"),
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW,
        verbose_name=_("Статус"),
    )
    contact = models.ForeignKey(
        "users.Contact", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="orders",
        verbose_name=_("Контакт для связи"),
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Создан"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Обновлён"))

    class Meta:
        verbose_name = _("Заказ")
        verbose_name_plural = _("Заказы")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Заказ #{self.pk} — {self.user.email} ({self.status})"

    @property
    def total_sum(self) -> float:
        return sum(item.line_total for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE,
        related_name="items", verbose_name=_("Заказ"),
    )
    product_info = models.ForeignKey(
        "products.ProductInfo", on_delete=models.CASCADE,
        related_name="order_items", verbose_name=_("Товар/магазин"),
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name=_("Количество"))

    class Meta:
        verbose_name = _("Позиция заказа")
        verbose_name_plural = _("Позиции заказов")
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product_info"],
                name="uniq_order_product_info",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product_info.product} x{self.quantity}"

    @property
    def line_total(self) -> float:
        return float(self.product_info.price) * self.quantity