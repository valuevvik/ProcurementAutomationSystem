from django.db import models
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    name = models.CharField(max_length=255, verbose_name=_("Название"))
    shops = models.ManyToManyField(
        "shops.Shop", related_name="categories", verbose_name=_("Магазины"),
    )

    class Meta:
        verbose_name = _("Категория")
        verbose_name_plural = _("Категории")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name=_("Название"))
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE,
        related_name="products", verbose_name=_("Категория"),
    )
    description = models.TextField(blank=True, null=True, verbose_name=_("Описание"))
    image = models.ImageField(upload_to="products/", blank=True, null=True, verbose_name=_("Изображение"))

    class Meta:
        verbose_name = _("Товар")
        verbose_name_plural = _("Товары")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProductInfo(models.Model):
    """Цена/остаток товара в конкретном магазине."""
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        related_name="infos", verbose_name=_("Товар"),
    )
    shop = models.ForeignKey(
        "shops.Shop", on_delete=models.CASCADE,
        related_name="product_infos", verbose_name=_("Магазин"),
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name=_("Цена"))
    price_rrc = models.DecimalField(max_digits=10, decimal_places=2, verbose_name=_("Рекомендованная цена"))
    quantity = models.PositiveIntegerField(default=0, verbose_name=_("Количество"))
    model = models.CharField(max_length=255, blank=True, null=True, verbose_name=_("Модель"))

    class Meta:
        verbose_name = _("Информация о товаре")
        verbose_name_plural = _("Информация о товарах")
        constraints = [
            models.UniqueConstraint(
                fields=["product", "shop", "model"],
                name="uniq_product_shop_model",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product} @ {self.shop} — {self.price}"


class ProductParameter(models.Model):
    """Настраиваемое поле (характеристика) товара."""
    name = models.CharField(max_length=255, verbose_name=_("Название"))

    class Meta:
        verbose_name = _("Параметр товара")
        verbose_name_plural = _("Параметры товаров")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProductParameterValue(models.Model):
    product_info = models.ForeignKey(
        ProductInfo, on_delete=models.CASCADE,
        related_name="parameters", verbose_name=_("Информация о товаре"),
    )
    parameter = models.ForeignKey(
        ProductParameter, on_delete=models.CASCADE,
        verbose_name=_("Параметр"),
    )
    value = models.CharField(max_length=255, verbose_name=_("Значение"))

    class Meta:
        verbose_name = _("Значение параметра")
        verbose_name_plural = _("Значения параметров")
        constraints = [
            models.UniqueConstraint(
                fields=["product_info", "parameter"],
                name="uniq_product_info_parameter",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.parameter}: {self.value}"