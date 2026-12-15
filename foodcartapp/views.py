from django.http import JsonResponse
from django.db import transaction
from rest_framework.response import Response
from django.templatetags.static import static
from rest_framework.decorators import api_view
from rest_framework.serializers import (
    Serializer, 
    CharField, 
    IntegerField, 
    PrimaryKeyRelatedField
)
from phonenumber_field.serializerfields import PhoneNumberField
from rest_framework.serializers import ModelSerializer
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

class OrderItemSerializer(Serializer):
    quantity = IntegerField(min_value=1)
    product = PrimaryKeyRelatedField(queryset=Product.objects.all())

class OrderSerializer(Serializer):
    id = IntegerField(read_only=True)
    firstname = CharField()
    lastname = CharField()
    address = CharField()
    phonenumber = PhoneNumberField(source='phone')
    products = OrderItemSerializer(many=True, allow_empty=False, write_only=True)

@api_view(['POST'])
def register_order(request):
    order_data = request.data
    serializer = OrderSerializer(data=order_data)
    serializer.is_valid(raise_exception=True)
    validated_data = serializer.validated_data
    
    firstname = validated_data['firstname']
    lastname = validated_data['lastname']
    phone = validated_data['phone']
    address = validated_data['address']
    with transaction.atomic():
        order = Order.objects.create(
            firstname=firstname,
            lastname=lastname,
            phone=phone,
            address=address,
        )
        
        for product in validated_data['products']:
            quantity = product['quantity']
            product_obj = product['product']
            OrderItem.objects.create(
                order=order,
                product=product_obj,
                quantity=quantity,
                price=product_obj.price)
    response_serializer = OrderSerializer(instance=order)
    return Response(response_serializer.data)
