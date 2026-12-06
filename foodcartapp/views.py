from django.http import JsonResponse
from rest_framework.response import Response
from django.templatetags.static import static
from rest_framework.decorators import api_view
import phonenumbers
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
    errors = {}

    if 'firstname' not in order_data:
        errors['firstname'] = 'Обязательное поле'
    if 'lastname' not in order_data:
        errors['lastname'] = 'Обязательное поле'
    if 'phonenumber' not in order_data:
        errors['phonenumber'] = 'Обязательное поле'
    if 'address' not in order_data:
        errors['address'] = 'Обязательное поле'
    if len(errors) >= 1:
        return Response(errors, status=400)

    if order_data['firstname'] is None:
        errors['firstname'] = 'Это поле не может быть пустым.'
    if order_data['lastname'] is None:
        errors['lastname'] = 'Это поле не может быть пустым.'
    if order_data['phonenumber'] is None:
        errors['phonenumber'] = 'Это поле не может быть пустым.'
    if order_data['address'] is None:
        errors['address'] = 'Это поле не может быть пустым.'
    if len(errors) >= 1:
        return Response(errors, status=400)

    if not isinstance(order_data['firstname'], str):
        errors['firstname'] = 'Ожидалась строка'
    if not isinstance(order_data['lastname'], str):
        errors['lastname'] = 'Ожидалась строка'
    if not isinstance(order_data['phonenumber'], str):
        errors['phonenumber'] = 'Ожидалась строка'
    if not isinstance(order_data['address'], str):
        errors['address'] = 'Ожидалась строка'
    if len(errors) >= 1:
        return Response(errors, status=400)

    if len(order_data['firstname']) == 0:
        errors['firstname'] = 'Это поле не может быть пустым.'
    if len(order_data['lastname']) == 0:
        errors['lastname'] = 'Это поле не может быть пустым.'
    if len(order_data['address']) == 0:
        errors['address'] = 'Это поле не может быть пустым.'
    if len(order_data['phonenumber']) == 0:
        errors['phonenumber'] = 'Это поле не может быть пустым.'
    if len(errors) >= 1:
        return Response(errors, status=400)

    try:
        parsed_phone = phonenumbers.parse(order_data['phonenumber'])
    except phonenumbers.NumberParseException:
        return Response({'phonenumber': 'Введен некорректный номер телефона.'}, status=400)
    if not phonenumbers.is_valid_number(parsed_phone):
        errors['phonenumber'] = 'Введен некорректный номер телефона.'
        return Response(errors, status=400)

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
    for product in products:
        product_id = product['product']
        try:
            product_obj = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'products': 'Такого товара не существует'}, status=400)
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
