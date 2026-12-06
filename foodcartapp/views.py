from django.http import JsonResponse
from rest_framework.response import Response
from django.templatetags.static import static
from rest_framework.decorators import api_view
import json


from .models import Product, Order, OrderItem


def banners_list_api(request):
    # FIXME move data to db?
    return JsonResponse([
        {
            'title': 'Burger',
            'src': static('burger.jpg'),
            'text': 'Tasty Burger at your door step',
        },
        {
            'title': 'Spices',
            'src': static('food.jpg'),
            'text': 'All Cuisines',
        },
        {
            'title': 'New York',
            'src': static('tasty.jpg'),
            'text': 'Food is incomplete without a tasty dessert',
        }
    ], safe=False, json_dumps_params={
        'ensure_ascii': False,
        'indent': 4,
    })

@api_view(['GET'])
def product_list_api(request):
    products = Product.objects.select_related('category').available()

    dumped_products = []
    for product in products:
        dumped_product = {
            'id': product.id,
            'name': product.name,
            'price': product.price,
            'special_status': product.special_status,
            'description': product.description,
            'category': {
                'id': product.category.id,
                'name': product.category.name,
            } if product.category else None,
            'image': product.image.url,
            'restaurant': {
                'id': product.id,
                'name': product.name,
            }
        }
        dumped_products.append(dumped_product)
    return Response(dumped_products)


@api_view(['POST'])
def register_order(request):
    order_data = request.data
    firstname = order_data['firstname']
    lastname = order_data['lastname']
    phone = order_data['phonenumber']
    address = order_data['address']
    if 'products' not in order_data:
        return Response({'products': 'Обязательное поле.'}, status=400)
    products = order_data['products']
    if products is None:
        return Response({'products': 'Это поле не может быть пустым.'}, status=400)
    if not isinstance(products, list):
        return Response({'products': 'Ожидался list со значениями, но был получен "str".'}, status=400)
    if len(products) == 0:
        return Response({'products': 'Этот список не может быть пустым.'}, status=400)
    order = Order.objects.create(
        firstname=firstname,
        lastname=lastname,
        phone=phone,
        address=address,
    )
    
    for product in products:
        product_id = product['product']
        quantity = product['quantity']
        product_obj = Product.objects.get(id=product_id)
        OrderItem.objects.create(
            order=order,
            product=product_obj,
            quantity=quantity)
    return Response({})
