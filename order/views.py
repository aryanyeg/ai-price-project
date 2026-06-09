import json

import requests
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.urls import reverse

from .models import Order, OrderDetail
from product.models import Product
from django.conf import settings

ZP_API_REQUEST = f"https://www.zarinpal.com/pg/rest/WebGate/PaymentRequest.json"
ZP_API_VERIFY = f"https://www.zarinpal.com/pg/rest/WebGate/PaymentVerification.json"
ZP_API_STARTPAY = f"https://www.zarinpal.com/pg/StartPay/"
description = "درگاه پرداخت آنلاین آموزشگاه آراد"
CallbackURL = 'http://127.0.0.1:8080/verify/'


@login_required
def send_request(request, price):
    global amount
    amount = price
    data = {
        "MerchantID": settings.MERCHANT,
        "Amount": amount,
        "Description": description,
        "CallbackURL": CallbackURL,
    }
    data = json.dumps(data)
    headers = {'content-type': 'application/json', 'content-length': str(len(data))}
    try:
        response = requests.post(ZP_API_REQUEST, data=data, headers=headers, timeout=10)

        if response.status_code == 200:
            response = response.json()
            if response['Status'] == 100:
                return redirect(ZP_API_STARTPAY + str(response['Authority']))
            else:
                return JsonResponse({'status': False, 'code': str(response['Status'])})
        return JsonResponse(response)
    except requests.exceptions.Timeout:
        return JsonResponse({'status': False, 'code': 'timeout'})
    except requests.exceptions.ConnectionError:
        return JsonResponse({'status': False, 'code': 'connection error'})


def verify(request, authority):
    current_order, created = Order.objects.get_or_create(is_paid=False, user_id=request.user.id)
    if current_order.total_price == 0:
        return redirect(reverse('order_detail_url'))
    data = {
        "MerchantID": settings.MERCHANT,
        "Amount": amount,
        "Authority": authority,
    }
    data = json.dumps(data)
    headers = {'content-type': 'application/json', 'content-length': str(len(data))}
    response = requests.post(ZP_API_VERIFY, data=data, headers=headers)
    if response.status_code == 200:
        response = response.json()
        if response['Status'] == 100:
            return {'status': True, 'RefID': response['RefID']}
        else:
            return {'status': False, 'code': 'پرداخت شما ناموفق بود'}
    return response


@login_required
def order_detail(request, order_id):
    order = Order.objects.get(id=order_id, user=request.user)
    context = {'order': order}
    return render(request, 'order/cart.html', context)


def add_to_order(request):
    pr_id = request.GET.get('product_id')
    count = request.GET.get('count')
    if request.user.is_authenticated:
        product = Product.published.filter(id=pr_id).first()
        if product is not None:
            this_order, create = Order.objects.get_or_create(is_pay=False, user_id=request.user.id)
            this_order_detail = this_order.orderdetail_set.filter(product_id=pr_id).first()
            if this_order_detail is not None:
                this_order_detail.count += int(count)
                this_order_detail.save()
            else:
                new_item = OrderDetail(order_id=this_order.id, product_id=pr_id, count=count)
                new_item.save()
            return JsonResponse({'status': 'success'})
        return JsonResponse({'status': 'product-not-found'})
    else:
        return JsonResponse({
            'status': 'not-login'
        })


@login_required
def user_cart(request):
    this_order, create = Order.objects.prefetch_related('orderdetail_set').get_or_create(is_pay=False,
                                                                                         user_id=request.user.id)
    context = {
        'order': this_order
    }
    return render(request, 'order/cart.html', context)


def remove_pr_from_order(request):
    product_id = request.GET.get('product_id')
    if product_id is None:
        return JsonResponse({
            'status': 'product_id_not_found'
        })
    this_order, create = Order.objects.prefetch_related('orderdetail_set').get_or_create(is_pay=False,
                                                                                         user_id=request.user.id)
    product = this_order.orderdetail_set.filter(product_id=product_id).first()
    if product is None:
        return JsonResponse({
            'status': 'product_not_found'
        })
    product.delete()
    this_order, create = Order.objects.prefetch_related('orderdetail_set').get_or_create(is_pay=False,
                                                                                         user_id=request.user.id)
    total = this_order.total_price
    context = {
        'order': this_order,
        'total_price': total
    }
    data = render_to_string('order/component/cart_component.html', context)
    return JsonResponse({
        'status': 'success',
        'content': data
    })


def change_order_item_count(request):
    item_id = request.GET.get('item_id')
    position = request.GET.get('position')
    if item_id is None or position is None:
        return JsonResponse({
            'status': 'item_id_not_found'
        })
    item = OrderDetail.objects.filter(id=item_id, order__user_id=request.user.id, order__is_pay=False).first()
    if item is None:
        return JsonResponse({
            'status': 'item_not_found'
        })
    if position == 'minus':
        if item.count == 1:
            item.delete()
        else:
            item.count -= 1
            item.save()
    elif position == 'plus':
        item.count += 1
        item.save()
    else:
        return JsonResponse({
            'status': 'position_not_found'
        })
    this_order = Order.objects.prefetch_related('orderdetail_set').get(is_pay=False, user_id=request.user.id)
    total = this_order.total_price
    context = {
        'order': this_order,
        'total_price': total
    }
    data = render_to_string('order/component/cart_component.html', context)
    return JsonResponse({
        'status': 'success',
        'content': data
    })
