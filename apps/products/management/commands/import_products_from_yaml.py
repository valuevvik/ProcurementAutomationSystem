"""
Импорт товаров из YAML-файлов.

Использование:
    python manage.py import_products_from_yaml
    python manage.py import_products_from_yaml --dir data/shops
    python manage.py import_products_from_yaml --file data/shops/shop.yaml
"""
from __future__ import annotations

import glob
import os
from typing import Any

import yaml
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.products.models import (
    Category,
    Parameter,
    Product,
    ProductInfo,
    ProductParameter,
)
from apps.shops.models import Shop


class Command(BaseCommand):
    help = "Импорт товаров из YAML-файлов"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dir", dest="directory", default="data/shops",
            help="Каталог с YAML-файлами (по умолчанию: data/shops)",
        )
        parser.add_argument(
            "--file", dest="filename", default=None,
            help="Импортировать один конкретный файл",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if options["filename"]:
            files = [options["filename"]]
        else:
            files = sorted(glob.glob(os.path.join(options["directory"], "*.yaml")))
            if not files:
                files = sorted(glob.glob(os.path.join(options["directory"], "*.yml")))

        if not files:
            raise CommandError(f"Не найдено YAML-файлов в '{options['directory']}'")

        self.stdout.write(f"Найдено файлов: {len(files)}")

        for path in files:
            try:
                self._import_file(path)
            except Exception as exc:  # noqa: BLE001
                self.stderr.write(self.style.ERROR(f"Ошибка '{path}': {exc}"))

        self.stdout.write(self.style.SUCCESS("Импорт завершён"))

    def _import_file(self, path: str) -> None:
        if not os.path.exists(path):
            raise CommandError(f"Файл не найден: {path}")

        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}

        with transaction.atomic():
            self._import_data(data)
        self.stdout.write(self.style.SUCCESS(f"[{os.path.basename(path)}] импортирован"))

    def _import_data(self, data: dict) -> None:
        shop_name = data.get("shop")
        if not shop_name:
            raise CommandError("В YAML отсутствует поле 'shop'")

        shop, _ = Shop.objects.get_or_create(name=shop_name)

        # --- 1. Категории ---
        category_map: dict[int, Category] = {}
        for cat in data.get("categories") or []:
            cat_id = cat.get("id")
            category, _ = Category.objects.get_or_create(name=cat["name"])
            category.shops.add(shop)
            if cat_id is not None:
                category_map[int(cat_id)] = category

        # --- 2. Товары ---
        # Удаляем старые цены этого магазина (как в методичке)
        ProductInfo.objects.filter(shop=shop).delete()

        goods = data.get("goods") or []
        for item in goods:
            cat_obj = category_map.get(int(item["category"]))
            if cat_obj is None:
                self.stderr.write(
                    self.style.WARNING(
                        f"Товар '{item.get('name')}' ссылается на "
                        f"несуществующую категорию {item.get('category')}"
                    )
                )
                continue

            product, _ = Product.objects.get_or_create(
                name=item["name"],
                category=cat_obj,
            )

            product_info = ProductInfo.objects.create(
                product=product,
                shop=shop,
                external_id=item["id"],
                model=item.get("model") or "",
                price=item["price"],
                price_rrc=item.get("price_rrc", item["price"]),
                quantity=item.get("quantity", 0),
            )

            for param_name, param_value in (item.get("parameters") or {}).items():
                parameter, _ = Parameter.objects.get_or_create(name=param_name)
                ProductParameter.objects.create(
                    product_info=product_info,
                    parameter=parameter,
                    value=str(param_value),
                )