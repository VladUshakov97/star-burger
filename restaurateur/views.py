from django import forms
from django.shortcuts import redirect, render
from django.views import View
from django.urls import reverse_lazy
from django.conf import settings
from geocoding.coordinators import fetch_coordinates
from django.contrib.auth.decorators import user_passes_test
from geopy.distance import geodesic

from django.contrib.auth import authenticate, login
from django.contrib.auth import views as auth_views


from foodcartapp.models import Product, Restaurant, Order, RestaurantMenuItem
from geocoding.models import Place


class Login(forms.Form):
    username = forms.CharField(
        label='Логин', max_length=75, required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Укажите имя пользователя'
        })
    )
    password = forms.CharField(
        label='Пароль', max_length=75, required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль'
        })
    )


class LoginView(View):
    def get(self, request, *args, **kwargs):
        form = Login()
        return render(request, "login.html", context={
            'form': form
        })

    def post(self, request):
        form = Login(request.POST)

        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)
                if user.is_staff:  # FIXME replace with specific permission
                    return redirect("restaurateur:RestaurantView")
                return redirect("start_page")

        return render(request, "login.html", context={
            'form': form,
            'ivalid': True,
        })


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy('restaurateur:login')


def is_manager(user):
    return user.is_staff  # FIXME replace with specific permission


@user_passes_test(is_manager, login_url='restaurateur:login')
def view_products(request):
    restaurants = list(Restaurant.objects.order_by('name'))
    products = list(Product.objects.prefetch_related('menu_items'))

    products_with_restaurant_availability = []
    for product in products:
        availability = {
            item.restaurant_id: item.availability
            for item in product.menu_items.all()
        }
        ordered_availability = [availability.get(
            restaurant.id, False) for restaurant in restaurants]

        products_with_restaurant_availability.append(
            (product, ordered_availability)
        )

    return render(request, template_name="products_list.html", context={
        'products_with_restaurant_availability': (
            products_with_restaurant_availability
        ),
        'restaurants': restaurants,
    })


@user_passes_test(is_manager, login_url='restaurateur:login')
def view_restaurants(request):
    return render(request, template_name="restaurants_list.html", context={
        'restaurants': Restaurant.objects.all(),
    })


def get_coordinates(address, coordinates):
    if address not in coordinates:
        coordinates[address] = fetch_coordinates(
            settings.GEO_APIKEY_YANDEX, address
        )
        if coordinates[address]:
            latitude, longitude = coordinates[address]
            Place.objects.create(
                latitude=latitude, longitude=longitude, address=address)
    return coordinates[address]


@user_passes_test(is_manager, login_url='restaurateur:login')
def view_orders(request):
    orders = Order.objects.with_total_price(
    ).exclude(status='delivered'
              ).prefetch_related('items'
                                 ).select_related('restaurant')

    restaurants_product = RestaurantMenuItem.objects.filter(
        availability=True
    ).select_related('restaurant')

    restaurants = {}

    for menu_item in restaurants_product:
        if menu_item.product_id not in restaurants:
            restaurants[menu_item.product_id] = []
        restaurants[menu_item.product_id].append(menu_item.restaurant)

    coordinates = {}

    places = Place.objects.all()
    for place in places:
        coordinates[place.address] = place.latitude, place.longitude

    for order in orders:
        restaurant_distance = {}
        order_lists = []
        suitable_restaurants = []

        for item in order.items.all():
            product_id = item.product_id
            available_restaurants = restaurants.get(product_id, [])
            order_lists.append(available_restaurants)

        if order_lists:
            for restaurant in order_lists[0]:
                for order_list in order_lists:
                    if restaurant not in order_list:
                        break
                else:
                    suitable_restaurants.append(restaurant)
        order.suitable_restaurants = suitable_restaurants

        if order.suitable_restaurants and not order.restaurant:
            order_address = order.address
            order_coordinates = get_coordinates(order_address, coordinates)

            if order_coordinates:
                for restaurant in order.suitable_restaurants:
                    restaurant_address = restaurant.address
                    restaurant_coordinates = get_coordinates(
                        restaurant_address, coordinates)

                    if restaurant_coordinates:
                        distance = geodesic(
                            order_coordinates, restaurant_coordinates).km
                        restaurant_distance[restaurant] = distance
        sorted_restaurants = sorted(
            restaurant_distance.items(), key=lambda item: item[1])
        order.sorted_restaurants = sorted_restaurants
    return render(
        request,
        template_name='order_items.html',
        context={'orders': orders}
    )
