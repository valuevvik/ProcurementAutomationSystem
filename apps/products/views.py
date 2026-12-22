from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.http import JsonResponse
from rest_framework.views import APIView
from requests import get
from yaml import Loader, load as load_yaml

from apps.products.models import (
    Category,
    Parameter,
    Product,
    ProductInfo,
    ProductParameter,
)
from apps.shops.models import Shop


class PartnerUpdate(APIView):
    """
    Обновление прайса от поставщика.

    POST /api/partner/update
    Body: {"url": "http://.../shop.yaml"}
    Доступ: только пользователь типа 'shop'.
    """

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"Status": False, "Error": "Log in required"}, status=403
            )

        if request.user.type != "shop":
            return JsonResponse(
                {"Status": False, "Error": "Только для магазинов"}, status=403
            )

        url = request.data.get("url")
        if not url:
            return JsonResponse(
                {"Status": False, "Errors": "Не указаны все необходимые аргументы"}
            )

        validate_url = URLValidator()
        try:
            validate_url(url)
        except ValidationError as e:
            return JsonResponse({"Status": False, "Error": str(e)})

        stream = get(url, timeout=10).content
        data = load_yaml(stream, Loader=Loader)

        shop_name = data.get("shop")
        if not shop_name:
            return JsonResponse({"Status": False, "Error": "В YAML нет поля 'shop'"})

        shop, _ = Shop.objects.get_or_create(
            name=shop_name, defaults={"user": request.user}
        )
        # Если магазин уже создан другим пользователем — привязываем текущего
        if shop.user_id is None:
            shop.user = request.user
            shop.save(update_fields=["user"])

        # --- Категории ---
        category_map: dict[int, Category] = {}
        for category in data.get("categories") or []:
            cat_obj, _ = Category.objects.get_or_create(name=category["name"])
            cat_obj.shops.add(shop)
            category_map[int(category["id"])] = cat_obj

        # --- Товары ---
        ProductInfo.objects.filter(shop=shop).delete()

        for item in data.get("goods") or []:
            cat_obj = category_map.get(int(item["category"]))
            if cat_obj is None:
                continue

            product, _ = Product.objects.get_or_create(
                name=item["name"], category=cat_obj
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
            for name, value in (item.get("parameters") or {}).items():
                parameter, _ = Parameter.objects.get_or_create(name=name)
                ProductParameter.objects.create(
                    product_info=product_info,
                    parameter=parameter,
                    value=str(value),
                )

        return JsonResponse({"Status": True})