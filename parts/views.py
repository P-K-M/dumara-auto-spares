from decimal import Decimal
import json

from django.shortcuts import (
    render,
    get_object_or_404
)

from django.http import JsonResponse, HttpResponse

from django.core.paginator import Paginator

from django.db.models import Q

from django.views.decorators.csrf import csrf_exempt

from django.template.loader import render_to_string

from django.core.exceptions import ObjectDoesNotExist

from .models import (
    Category,
    Part,
    Specification,
    Fitment,
    OENumber,
    Vehicle,
    ServiceStation,
    Order,
    OrderItem,
    Brand,
    RequestPart
)

from .services.mpesa import stk_push

from .services.timeline import log_order_event

from .utils.email import (
    send_admin_part_request_notification,
    send_admin_order_notification,
    send_admin_payment_notification,
    send_customer_receipt
)

from .utils.invoice import generate_invoice_pdf

from django.shortcuts import render, redirect

from django.contrib import messages

from .forms import RequestPartForm

from django.contrib.auth.decorators import login_required

from django.shortcuts import redirect
from .models import (
    SavedVehicle,
    Vehicle,
    Fitment,
)

from .forms import AddVehicleForm

from django.urls import reverse

from .models import Wishlist

# ================= PAGES =================

def home(request):

    featured_parts = (
        Part.objects
        .filter(
            is_active=True,
            quantity__gt=0
        )
        .order_by('-created_at')[:8]
    )

    # Image filenames are mapped to the correct vehicle names.
    # The existing image files contain several incorrectly named logos.
    brands = [
        ("hyundai", "Toyota"),
        ("toyota", "Nissan"),
        ("honda", "Mazda"),
        ("subaru", "Subaru"),
        ("mazda", "Honda"),
        ("nissan", "Hyundai"),
        ("mitsubishi", "Mitsubishi"),
        ("isuzu", "Isuzu"),
    ]

    context = {
        "show_sidebar": True,
        "featured_parts": featured_parts,
        "brands": brands,
    }

    return render(
        request,
        "parts/home.html",
        context
    )

def part_detail(request, part_number):
    part = get_object_or_404(Part, part_number=part_number)

    return render(request, 'parts/part_detail.html', {
        'part': part,
        'specs': Specification.objects.filter(part=part).order_by('id'),
        'fitments': Fitment.objects.filter(part=part).select_related('vehicle'),
        'oes': OENumber.objects.filter(part=part),
    })


# ================= SHOP PAGE =================

def shop_view(request):

    categories = Category.objects.all()

    brands = Brand.objects.all()

    conditions = (
        Part.objects
        .values_list(
            'condition',
            flat=True
        )
        .order_by('condition')
        .distinct()
    )

    context = {

        'categories': categories,
        'brands': brands,
        'conditions': conditions,
        'show_sidebar': True

    }

    return render(
        request,
        'parts/shop.html',
        context
    )

def shop_by_vehicle_view(request):

    categories = Category.objects.all()

    brands = Brand.objects.all()

    conditions = (
        Part.objects
        .values_list(
            'condition',
            flat=True
        )
        .order_by('condition')
        .distinct()
    )

    context = {

        'categories': categories,
        'brands': brands,
        'conditions': conditions,
        'show_sidebar': False,

    }

    return render(
        request,
        'parts/shop_by_vehicle.html',
        context
    )

# ================= CATEGORY PAGE =================

def category_view(request, slug):

    category = get_object_or_404(
        Category,
        slug=slug
    )

    categories = Category.objects.all()

    brands = Brand.objects.all()

    conditions = (
        Part.objects
        .values_list(
            'condition',
            flat=True
        )
        .distinct()
    )

    context = {

        'category': category,
        'categories': categories,
        'brands': brands,
        'conditions': conditions,
        'show_sidebar': True

    }

    return render(
        request,
        'parts/category.html',
        context
    )

def view_cart(request):
    cart = request.session.get('cart', {})
    items = []
    total = 0

    for pn, qty in cart.items():
        try:
            part = Part.objects.get(part_number=pn)
            subtotal = part.price * qty
            total += subtotal

            items.append({
                "part": part,
                "qty": qty,
                "subtotal": subtotal
            })
        except:
            continue

    return render(request, "parts/cart.html", {"items": items, "total": total})


# ================= API =================

def get_categories(request):
    categories = Category.objects.all()

    data = [
        {
            "name": c.name,
            "slug": c.slug
        }
        for c in categories
    ]

    return JsonResponse(data, safe=False)

# ================= SEARCH PAGE =================

def search_results_view(request):

    query = request.GET.get(
        "q",
        ""
    ).strip()

    return render(

        request,

        "parts/search_results.html",

        {
            "query": query
        }

    )


# ================= AJAX SEARCH =================

def ajax_search_parts(request):

    try:

        # ================= BASE QUERYSET =================

        queryset = (

            Part.objects

            .filter(is_active=True)

            .select_related(
                'brand',
                'category'
            )

            .prefetch_related(
                'fitments__vehicle',
                'oe_numbers'
            )

            .order_by('-id')

            .distinct()

        )

        # ================= SEARCH QUERY =================

        query = request.GET.get(
            "q",
            ""
        ).strip()

        related_parts = Part.objects.none()

        if query:

            words = [
                w.strip()
                for w in query.split()
                if w.strip()
            ]

            # ---------------------------------
            # STRICT SEARCH
            # Every word must match somewhere
            # ---------------------------------

            strict_q = Q()

            for word in words:

                word_q = (

                        Q(part_number__icontains=word)
                        |
                        Q(name__icontains=word)
                        |
                        Q(description__icontains=word)
                        |
                        Q(category__name__icontains=word)
                        |
                        Q(category__slug__icontains=word)
                        |
                        Q(brand__name__icontains=word)
                        |
                        Q(fitments__vehicle__make__icontains=word)
                        |
                        Q(fitments__vehicle__model__icontains=word)
                        |
                        Q(fitments__vehicle__engine__icontains=word)
                        |
                        Q(oe_numbers__oe_number__icontains=word)
                        |
                        Q(oe_numbers__manufacturer__icontains=word)

                )

                if strict_q:

                    strict_q &= word_q

                else:

                    strict_q = word_q

            queryset = queryset.filter(
                strict_q
            ).distinct()

            # ---------------------------------
            # RELATED PRODUCTS
            # ---------------------------------

            if not queryset.exists():

                broad_q = Q()

                for word in words:
                    broad_q |= (

                            Q(name__icontains=word)
                            |
                            Q(category__name__icontains=word)
                            |
                            Q(brand__name__icontains=word)
                            |
                            Q(fitments__vehicle__make__icontains=word)
                            |
                            Q(fitments__vehicle__model__icontains=word)

                    )

                related_parts = (

                    Part.objects

                    .filter(
                        is_active=True
                    )

                    .filter(
                        broad_q
                    )

                    .distinct()

                    .select_related(
                        'brand',
                        'category'
                    )

                    [:8]

                )

        # ================= CATEGORY FILTER =================

        category_slug = request.GET.get(
            'category',
            ''
        ).strip()

        if category_slug:
            queryset = queryset.filter(
                category__slug__iexact=category_slug
            )

        # ================= PART NAME FILTER =================

        part_name = request.GET.get(
            'part_name',
            ''
        ).strip()

        if part_name:
            queryset = queryset.filter(
                name__icontains=part_name
            )

        # ================= PRICE FILTER =================

        min_price = request.GET.get(
            'min_price',
            ''
        ).strip()

        max_price = request.GET.get(
            'max_price',
            ''
        ).strip()

        if min_price:

            queryset = queryset.filter(
                price__gte=min_price
            )

        if max_price:

            queryset = queryset.filter(
                price__lte=max_price
            )

        # ================= BRAND FILTER =================

        brands = request.GET.getlist(
            'brands[]'
        )

        if brands:

            queryset = queryset.filter(
                brand_id__in=brands
            )

        # ================= CONDITION FILTER =================

        conditions = request.GET.getlist(
            'conditions[]'
        )

        if conditions:

            queryset = queryset.filter(
                condition__in=conditions
            )

        # ================= VEHICLE FILTERS =================

        make = request.GET.get(
            'make',
            ''
        ).strip()

        model = request.GET.get(
            'model',
            ''
        ).strip()

        year = request.GET.get(
            'year',
            ''
        ).strip()

        engine = request.GET.get(
            'engine',
            ''
        ).strip()

        if make:

            queryset = queryset.filter(
                fitments__vehicle__make__iexact=make
            )

        if model:

            queryset = queryset.filter(
                fitments__vehicle__model__iexact=model
            )

        if year:

            queryset = queryset.filter(
                fitments__vehicle__year_range__iexact=year
            )

        if engine:

            queryset = queryset.filter(
                fitments__vehicle__engine__iexact=engine
            )

        # ================= FINAL DISTINCT =================

        queryset = queryset.distinct()

        # ================= DEBUGGING =================

        print("\n========== SEARCH DEBUG ==========")

        print("QUERY:", query)

        print("CATEGORY:", category_slug)

        print("MAKE:", make)

        print("MODEL:", model)

        print("YEAR:", year)

        print("ENGINE:", engine)

        print("RESULT COUNT:", queryset.count())

        print(queryset.query)

        print("==================================\n")

        # ================= PAGINATION =================

        paginator = Paginator(
            queryset,
            12
        )

        page = request.GET.get(
            'page',
            1
        )

        page_obj = paginator.get_page(page)

        # ================= HTML RENDER =================

        html = render_to_string(

            'partials/product_grid.html',

            {
                'parts': page_obj,
                'query': query,
                'related_parts': related_parts,
            },

            request=request

        )

        # ================= RESPONSE =================

        return JsonResponse({

            'success': True,

            'html': html,

            "query": query,

            'count': paginator.count,

            'total_pages': paginator.num_pages,

            'current_page': page_obj.number

        })

    except Exception as e:

        print("\n========== SEARCH ERROR ==========")

        print(str(e))

        print("==================================\n")

        return JsonResponse({

            'success': False,

            'error': str(e)

        }, status=500)


# ================= VEHICLE DROPDOWNS =================

def get_makes(request):

    makes = (

        Vehicle.objects

        .order_by('make')

        .values_list(
            'make',
            flat=True
        )

        .distinct()

    )

    return JsonResponse(
        list(makes),
        safe=False
    )


def get_models(request):

    make = request.GET.get('make')

    models = (

        Vehicle.objects

        .filter(make=make)

        .order_by('model')

        .values_list(
            'model',
            flat=True
        )

        .distinct()

    )

    return JsonResponse(
        list(models),
        safe=False
    )


def get_years(request):

    make = request.GET.get('make')

    model = request.GET.get('model')

    years = (

        Vehicle.objects

        .filter(
            make=make,
            model=model
        )

        .order_by('year_range')

        .values_list(
            'year_range',
            flat=True
        )

        .distinct()

    )

    return JsonResponse(
        list(years),
        safe=False
    )


def get_engines(request):

    make = request.GET.get('make')

    model = request.GET.get('model')

    year = request.GET.get('year')

    engines = (

        Vehicle.objects

        .filter(
            make=make,
            model=model,
            year_range=year
        )

        .order_by('engine')

        .values_list(
            'engine',
            flat=True
        )

        .distinct()

    )

    return JsonResponse(
        list(engines),
        safe=False
    )


# ================= CART =================

@csrf_exempt
def add_to_cart(request):
    try:
        data = json.loads(request.body)
        pn = data.get('part_number')

        cart = request.session.get('cart', {})
        cart[pn] = cart.get(pn, 0) + 1
        request.session['cart'] = cart

        return JsonResponse({
            "cart_count": sum(cart.values())
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


def cart_count(request):
    cart = request.session.get('cart', {})
    return JsonResponse({"cart_count": sum(cart.values())})


@csrf_exempt
def remove_from_cart(request):
    data = json.loads(request.body)
    pn = data.get('part_number')

    cart = request.session.get('cart', {})

    if pn in cart:
        del cart[pn]

    request.session['cart'] = cart

    return JsonResponse(build_cart_response(cart))


@csrf_exempt
def update_cart(request):
    data = json.loads(request.body)
    pn = data.get('part_number')
    change = int(data.get('change', 0))

    cart = request.session.get('cart', {})

    if pn in cart:
        cart[pn] += change
        if cart[pn] <= 0:
            del cart[pn]

    request.session['cart'] = cart

    return JsonResponse(build_cart_response(cart))


@csrf_exempt
def clear_cart(request):
    request.session['cart'] = {}
    return JsonResponse(build_cart_response({}))


def build_cart_response(cart):
    items = []
    total = 0

    for pn, qty in cart.items():
        try:
            part = Part.objects.get(part_number=pn)
            subtotal = float(part.price * qty)
            total += subtotal

            items.append({
                "part_number": pn,
                "name": part.name,
                "qty": qty,
                "subtotal": subtotal
            })
        except:
            continue

    return {
        "cart_count": sum(cart.values()),
        "items": items,
        "total": total
    }

# def request_part(request):
#     """
#     Allow customers to request a vehicle part that
#     is not currently available in our inventory.
#     """
#
#     if request.method == "POST":
#
#         form = RequestPartForm(
#             request.POST,
#             request.FILES,
#         )
#
#         if form.is_valid():
#
#             # =================================================
#             # SAVE REQUEST
#             # =================================================
#
#             part_request = form.save()
#
#             # =================================================
#             # SEND ADMIN EMAIL
#             # =================================================
#
#             try:
#
#                 send_admin_part_request_notification(
#                     part_request
#                 )
#
#             except Exception as e:
#
#                 # Do not prevent the customer's request
#                 # from being completed if email fails.
#
#                 print(
#                     "ADMIN PART REQUEST EMAIL ERROR:",
#                     e
#                 )
#
#             # =================================================
#             # SUCCESS MESSAGE
#             # =================================================
#
#             messages.success(
#                 request,
#                 (
#                     "Your part request has been submitted successfully. "
#                     "Our team will contact you as soon as we find "
#                     "the required part."
#                 )
#             )
#
#             # =================================================
#             # REDIRECT
#             # =================================================
#
#             return redirect(
#                 "parts:request_submitted",
#                 request_number=part_request.request_number,
#             )
#
#     else:
#
#         form = RequestPartForm()
#
#     return render(
#         request,
#         "parts/request_part.html",
#         {
#             "form": form,
#         },
#     )

def request_part(request):
    """
    Allow customers to request a vehicle part that
    is not currently available in our inventory.
    """

    if request.method == "POST":

        form = RequestPartForm(
            request.POST,
            request.FILES,
        )

        print("========================================")
        print("REQUEST PART POST RECEIVED")
        print("FORM VALID:", form.is_valid())
        print("FORM ERRORS:", form.errors)
        print("========================================")

        if form.is_valid():

            # =================================================
            # SAVE REQUEST
            # =================================================

            part_request = form.save()

            print("========================================")
            print("REQUEST SAVED")
            print("ID:", part_request.id)
            print("REQUEST NUMBER:", part_request.request_number)
            print("========================================")

            # =================================================
            # SEND ADMIN EMAIL
            # =================================================

            try:

                send_admin_part_request_notification(
                    part_request
                )

            except Exception as e:

                print(
                    "ADMIN PART REQUEST EMAIL ERROR:",
                    e
                )

            # =================================================
            # SUCCESS MESSAGE
            # =================================================

            messages.success(
                request,
                (
                    "Your part request has been submitted successfully. "
                    "Our team will contact you as soon as we find "
                    "the required part."
                )
            )

            # =================================================
            # REDIRECT
            # =================================================

            return redirect(
                "parts:request_submitted",
                request_number=part_request.request_number,
            )

    else:

        form = RequestPartForm()

    return render(
        request,
        "parts/request_part.html",
        {
            "form": form,
        },
    )

def request_submitted(request, request_number):

    part_request = get_object_or_404(
        RequestPart,
        request_number=request_number,
    )

    return render(
        request,
        "parts/request_submitted.html",
        {
            "part_request": part_request,
        },
    )


# ================= CHECKOUT =================

def checkout(request):
    cart = request.session.get('cart', {})
    items = []
    total = 0

    for pn, qty in cart.items():
        try:
            part = Part.objects.get(part_number=pn)
            subtotal = part.price * qty
            total += subtotal

            items.append({
                "part": part,
                "qty": qty,
                "subtotal": subtotal
            })
        except:
            continue

    return render(request, "parts/checkout.html", {
        "items": items,
        "total": total
    })


# ================= PAYMENT =================

@csrf_exempt
def process_payment(request):

    data = json.loads(request.body)

    phone = data.get("phone")
    payment_phone = data.get("payment_phone") or phone
    payment_method = data.get("payment_method", "mpesa")  # 🔥 NEW
    delivery_type = data.get("delivery_type", "pickup")
    station = data.get("station")
    address = data.get("address")
    city = data.get("city")

    if not phone:
        return JsonResponse({"error": "Phone number required"}, status=400)

    cart = request.session.get('cart', {})
    total = Decimal("0.00")

    # 🔥 DETERMINE STATUS BASED ON PAYMENT METHOD
    # status = "PENDING" if payment_method == "mpesa" else "COD_PENDING"

    # ================= ORDER STATUS =================

    if payment_method == "mpesa":

        initial_status = "PENDING"
        initial_payment_status = "PENDING"

    else:  # COD

        initial_status = "CONFIRMED"
        initial_payment_status = "PENDING"

    order = Order.objects.create(

        user=request.user
        if request.user.is_authenticated
        else None,

        first_name=data.get("first_name"),

        last_name=data.get("last_name"),

        email=data.get("email"),

        phone=phone,

        payment_phone=payment_phone,

        total=Decimal("0.00"),

        status=initial_status,

        payment_status=initial_payment_status,

        delivery_type=delivery_type,

        station=station,

        address=address,

        city=city,

        payment_method=payment_method
    )

    # 🔥 CREATE ORDER ITEMS
    for pn, qty in cart.items():
        part = Part.objects.get(part_number=pn)

        price = Decimal(part.price)
        subtotal = price * qty
        total += subtotal

        OrderItem.objects.create(
            order=order,
            part_name=part.name,
            part_number=pn,
            price=price,
            quantity=qty
        )

    order.total = total
    order.save()

    log_order_event(
        order,
        "ORDER_CREATED",
        f"Order created via {payment_method.upper()}"
    )

    # 🔥 ADMIN NOTIFICATION (ALWAYS)
    try:
        send_admin_order_notification(order)
    except Exception as e:
        print("Admin notification failed:", e)

    # ================= PAYMENT LOGIC =================

    message = "Order created"

    if payment_method == "mpesa":

        try:
            stk_response = stk_push(
                order,
                payment_phone,
                float(total)
            )

            if stk_response.get("error"):
                log_order_event(
                    order,
                    "PAYMENT_FAILED",
                    stk_response["error"]
                )

                return JsonResponse({
                    "error": stk_response["error"]
                }, status=500)

            log_order_event(
                order,
                "STK_PUSH_SENT",
                f"STK Push sent to {payment_phone}"
            )
        except Exception as e:
            return JsonResponse({
                "error": "Payment initiation failed",
                "details": str(e)
            }, status=500)

        message = "STK Push sent"


    elif payment_method == "cod":
        log_order_event(
            order,
            "ORDER_CREATED",
            "Cash on Delivery order confirmed"
        )

        message = "Order placed successfully"

    # CLEAR CART
    request.session['cart'] = {}

    return JsonResponse({
        "message": message,
        "invoice": order.invoice_number,
        "order_id": order.id,
        "total": float(total),
        "payment_method": payment_method
    })

def payment_status_page(request):

    transaction = None

    if request.method == "POST":

        code = request.POST.get(
            "transaction_code"
        )

        order = Order.objects.filter(
            mpesa_receipt=code
        ).first()

        if order:

            transaction = {
                "code": order.mpesa_receipt,
                "amount": order.total,
                "phone": order.phone,
                "status": order.payment_status
            }

    return render(
        request,
        "parts/payment_status.html",
        {
            "transaction": transaction
        }
    )

def contact_page(request):
    return render(request, "parts/contact.html")

def my_orders_page(request):
    return render(request, "parts/my_orders.html")

def track_order_page(request):
    return render(request, "parts/track_order.html")

def track_order_api(request):

    query = request.GET.get("q")

    if not query:
        return JsonResponse({
            "error": "Enter phone or invoice"
        }, status=400)

    order = (
        Order.objects.filter(invoice_number=query).first()
        or
        Order.objects.filter(phone=query)
        .order_by("-created_at")
        .first()
    )

    if not order:
        return JsonResponse({
            "error": "Order not found"
        }, status=404)

    items = OrderItem.objects.filter(order=order)

    return JsonResponse({

        "invoice": order.invoice_number,

        "customer_name": order.customer_name,

        "status": order.status,

        "total": float(order.total),

        "payment_method": order.payment_method,

        "delivery_type": order.delivery_type,

        "city": order.city,

        "address": order.address,

        "created_at": order.created_at.strftime("%d %b %Y"),

        "tracking_notes": order.tracking_notes,

        "estimated_delivery": (
            order.estimated_delivery.strftime("%d %b %Y")
            if order.estimated_delivery
            else None
        ),

        "items": [
            {
                "name": i.part_name,
                "qty": i.quantity,
                "price": i.price
            }
            for i in items
        ]
    })

def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id
    )

    return render(
        request,
        "orders/success.html",
        {
            "order": order
        }
    )

@csrf_exempt
def cancel_order(request):

    try:
        data = json.loads(request.body)
        order_id = data.get("order_id")

        order = Order.objects.get(id=order_id)

        if order.status in ["SHIPPED", "DELIVERED"]:
            return JsonResponse({
                "error": "Cannot cancel a paid order"
            }, status=400)

        order.status = "CANCELLED"
        order.save()

        log_order_event(
            order,
            "ORDER_CANCELLED",
            "Customer cancelled the order"
        )

        return JsonResponse({
            "message": "Order cancelled successfully"
        })


    except ObjectDoesNotExist:
        return JsonResponse({"error": "Order not found"}, status=404)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ================= STATIONS =================

def get_stations(request):
    city = request.GET.get('city')

    stations = ServiceStation.objects.filter(is_active=True)

    if city:
        stations = stations.filter(city__icontains=city)

    return JsonResponse([
        {
            "name": s.name,
            "city": s.city,
            "address": s.address
        }
        for s in stations
    ], safe=False)

@csrf_exempt
def mpesa_callback(request):

    try:

        data = json.loads(request.body)

        result = data.get("Body", {}).get("stkCallback", {})

        result_code = result.get("ResultCode")

        checkout_request_id = result.get("CheckoutRequestID")

        merchant_request_id = result.get("MerchantRequestID")

        print("\n========== MPESA CALLBACK ==========")
        print("CheckoutRequestID:", checkout_request_id)
        print("MerchantRequestID:", merchant_request_id)
        print("ResultCode:", result_code)

        # ============================================
        # FIND ORDER
        # ============================================

        order = Order.objects.filter(
            checkout_request_id=checkout_request_id
        ).first()

        if not order:

            print("❌ Order not found for callback")

            return JsonResponse({
                "ResultCode": 0,
                "ResultDesc": "Accepted"
            })

        # ============================================
        # PAYMENT FAILED
        # ============================================

        if result_code != 0:

            order.payment_status = "FAILED"

            order.save(update_fields=["payment_status"])

            log_order_event(
                order,
                "PAYMENT_FAILED",
                f"M-Pesa payment failed. ResultCode: {result_code}"
            )

            print(f"❌ Payment failed for {order.invoice_number}")

            return JsonResponse({
                "ResultCode": 0,
                "ResultDesc": "Accepted"
            })

        # ============================================
        # EXTRACT CALLBACK METADATA
        # ============================================

        metadata = result.get(
            "CallbackMetadata",
            {}
        ).get(
            "Item",
            []
        )

        receipt = next(
            (
                item.get("Value")
                for item in metadata
                if item.get("Name") == "MpesaReceiptNumber"
            ),
            None
        )

        phone = next(
            (
                str(item.get("Value"))
                for item in metadata
                if item.get("Name") == "PhoneNumber"
            ),
            ""
        )

        amount = next(
            (
                item.get("Value")
                for item in metadata
                if item.get("Name") == "Amount"
            ),
            None
        )

        transaction_date = next(
            (
                item.get("Value")
                for item in metadata
                if item.get("Name") == "TransactionDate"
            ),
            None
        )

        # ============================================
        # PREVENT DUPLICATE CALLBACK PROCESSING
        # ============================================

        if order.payment_status == "PAID":

            print(
                f"⚠️ Duplicate callback ignored for "
                f"{order.invoice_number}"
            )

            return JsonResponse({
                "ResultCode": 0,
                "ResultDesc": "Accepted"
            })

        # ============================================
        # UPDATE ORDER
        # ============================================

        order.status = "CONFIRMED"

        order.payment_status = "PAID"

        order.mpesa_receipt = receipt

        order.phone = phone or order.phone

        order.save()

        # ============================================
        # TIMELINE LOG
        # ============================================

        log_order_event(
            order,
            "PAYMENT_CONFIRMED",
            f"M-Pesa payment confirmed. Receipt: {receipt}"
        )

        # ============================================
        # FETCH ORDER ITEMS
        # ============================================

        items = OrderItem.objects.filter(order=order)

        # ============================================
        # GENERATE PDF INVOICE
        # ============================================

        pdf_file = None

        try:

            pdf_file = generate_invoice_pdf(order, items)

            log_order_event(
                order,
                "INVOICE_GENERATED",
                "Invoice PDF generated successfully"
            )

            print(
                f"✅ Invoice PDF generated for "
                f"{order.invoice_number}"
            )

        except Exception as e:

            print("❌ PDF generation error:", str(e))

            log_order_event(
                order,
                "INVOICE_GENERATION_FAILED",
                str(e)
            )

        # ============================================
        # ADMIN PAYMENT EMAIL
        # ============================================

        try:

            send_admin_payment_notification(order)

            log_order_event(
                order,
                "ADMIN_EMAIL_SENT",
                "Admin payment notification email sent"
            )

            print("✅ Admin payment email sent")

        except Exception as e:

            print("❌ Admin email error:", str(e))

            log_order_event(
                order,
                "ADMIN_EMAIL_FAILED",
                str(e)
            )

        # ============================================
        # CUSTOMER RECEIPT EMAIL
        # ============================================

        try:

            if order.email:

                send_customer_receipt(order, pdf_file)

                log_order_event(
                    order,
                    "CUSTOMER_EMAIL_SENT",
                    f"Receipt emailed to {order.email}"
                )

                print(
                    f"✅ Customer receipt sent to "
                    f"{order.email}"
                )

            else:

                print("⚠️ Customer email missing")

        except Exception as e:

            print("❌ Customer email error:", str(e))

            log_order_event(
                order,
                "CUSTOMER_EMAIL_FAILED",
                str(e)
            )

        # ============================================
        # SUCCESS LOGGING
        # ============================================

        print(f"✅ Payment confirmed for {order.invoice_number}")
        print(f"✅ Receipt: {receipt}")
        print(f"✅ Amount: {amount}")
        print(f"✅ Transaction Date: {transaction_date}")

        return JsonResponse({
            "ResultCode": 0,
            "ResultDesc": "Accepted"
        })

    except json.JSONDecodeError:

        print("❌ Invalid JSON callback received")

        return JsonResponse({
            "ResultCode": 1,
            "ResultDesc": "Invalid JSON"
        })

    except Exception as e:

        print("❌ Callback error:", str(e))

        return JsonResponse({
            "ResultCode": 1,
            "ResultDesc": "Error"
        })

# =========================================================
# INFORMATION PAGES
# =========================================================

# =========================================================
# MY GARAGE
# =========================================================

@login_required
def garage(request):

    vehicles = (
        SavedVehicle.objects
        .filter(user=request.user)
        .order_by("-created_at")
    )

    garage = []

    for saved in vehicles:

        compatible_parts = (
            Fitment.objects.filter(
                vehicle__make=saved.make,
                vehicle__model=saved.model,
                vehicle__year_range=saved.year,
                vehicle__engine=saved.engine,
                part__is_active=True,
            )
            .values("part")
            .distinct()
            .count()
        )

        garage.append({
            "vehicle": saved,
            "compatible_parts": compatible_parts,
        })

    context = {

        "garage": garage,

        "vehicle_count": vehicles.count(),

        "show_sidebar": True,

    }

    return render(
        request,
        "parts/garage.html",
        context,
    )

# =========================================================
# ADD VEHICLE
# =========================================================

@login_required
def add_vehicle(request):

    if request.method == "POST":

        form = AddVehicleForm(request.POST)

        if form.is_valid():

            vehicle = form.save(commit=False)

            vehicle.user = request.user

            vehicle.save()

            messages.success(
                request,
                "Vehicle added successfully."
            )

            return redirect("parts:garage")

    else:

        form = AddVehicleForm()

    return render(
        request,
        "parts/add_vehicle.html",
        {
            "form": form,
            "show_sidebar": True,
        },
    )

# =========================================================
# EDIT VEHICLE
# =========================================================

@login_required
def edit_vehicle(request, pk):

    vehicle = get_object_or_404(
        SavedVehicle,
        pk=pk,
        user=request.user,
    )

    if request.method == "POST":

        form = AddVehicleForm(
            request.POST,
            instance=vehicle,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Vehicle updated successfully."
            )

            return redirect("parts:garage")

    else:

        form = AddVehicleForm(
            instance=vehicle,
        )

    return render(
        request,
        "parts/add_vehicle.html",
        {
            "form": form,
            "vehicle": vehicle,
            "show_sidebar": True,
        },
    )

# =========================================================
# DELETE VEHICLE
# =========================================================

@login_required
def delete_vehicle(request, pk):

    vehicle = get_object_or_404(
        SavedVehicle,
        pk=pk,
        user=request.user,
    )

    if request.method == "POST":

        vehicle.delete()

        messages.success(
            request,
            "Vehicle removed from your garage."
        )

        return redirect("parts:garage")

    return render(
        request,
        "parts/delete_vehicle.html",
        {
            "vehicle": vehicle,
            "show_sidebar": True,
        },
    )

# =========================================================
# GARAGE HELPERS
# =========================================================

def get_vehicle_compatibility_count(saved_vehicle):
    """
    Returns the number of active parts compatible
    with a saved vehicle.
    """

    fitments = Fitment.objects.filter(

        vehicle__make__iexact=saved_vehicle.make,

        vehicle__model__iexact=saved_vehicle.model,

        vehicle__year_range__iexact=saved_vehicle.year,

    )

    if saved_vehicle.engine:

        fitments = fitments.filter(
            vehicle__engine__iexact=saved_vehicle.engine
        )

    return (

        Part.objects

        .filter(

            is_active=True,

            fitments__in=fitments

        )

        .distinct()

        .count()

    )


def get_vehicle_categories(saved_vehicle):
    """
    Returns the number of categories available
    for a saved vehicle.
    """

    fitments = Fitment.objects.filter(

        vehicle__make__iexact=saved_vehicle.make,

        vehicle__model__iexact=saved_vehicle.model,

        vehicle__year_range__iexact=saved_vehicle.year,

    )

    if saved_vehicle.engine:

        fitments = fitments.filter(
            vehicle__engine__iexact=saved_vehicle.engine
        )

    return (

        Category.objects

        .filter(

            parts__fitments__in=fitments

        )

        .distinct()

        .count()

    )

@login_required
def dashboard(request):

    orders = Order.objects.filter(
        user=request.user
    ).order_by("-created_at")

    context = {

        "total_orders": orders.count(),

        "pending_orders": orders.filter(
            status="PENDING"
        ).count(),

        "completed_orders": orders.filter(
            status="DELIVERED"
        ).count(),

        "recent_orders": orders[:5],

        # Placeholder until Saved Vehicles are implemented
        "vehicles": [],

    }

    return render(
        request,
        "parts/dashboard.html",
        context,
    )

@login_required
def wishlist(request):
    wishlist_items = (
        Wishlist.objects
        .filter(user=request.user)
        .select_related("part")
    )

    return render(
        request,
        "parts/wishlist.html",
        {
            "wishlist_items": wishlist_items,
        },
    )

@login_required
def browse_vehicle_parts(request, pk):

    vehicle = get_object_or_404(
        SavedVehicle,
        pk=pk,
        user=request.user,
    )

    return redirect(
        "{}?make={}&model={}&year={}&engine={}".format(
            reverse("parts:shop"),
            vehicle.make,
            vehicle.model,
            vehicle.year,
            vehicle.engine,
        )
    )

def _static_page(request, template_name):
    """
    Render a static information page.
    """

    context = {

        "show_sidebar": True,

    }

    return render(
        request,
        template_name,
        context,
    )

def faqs(request):

    return _static_page(
        request,
        "parts/faqs.html",
    )

def returns_policy(request):

    return _static_page(
        request,
        "parts/returns_policy.html",
    )

def privacy_policy(request):

    return _static_page(
        request,
        "parts/privacy_policy.html",
    )

# =========================================================
# TERMS & CONDITIONS
# =========================================================

def terms(request):
    """
    Terms & Conditions page.
    """
    return _static_page(
        request,
        "parts/terms.html",
    )

# =========================================================
# SHIPPING & DELIVERY POLICY
# =========================================================

def shipping_policy(request):
    """
    Shipping & Delivery Policy page.
    """
    return _static_page(
        request,
        "parts/shipping_policy.html",
    )

# =========================================================
# DUMARA BRANDED PRODUCT SHARING IMAGE
# =========================================================

def product_share_image(request, part_number):
    from .services.social_images import render_product_share_image

    part = get_object_or_404(
        Part.objects.select_related("brand").prefetch_related("specifications"),
        part_number=part_number,
        is_active=True
    )

    image_format = request.GET.get("format", "landscape").lower()

    if image_format not in ("landscape", "portrait"):
        return JsonResponse(
            {"error": "Unsupported image format."},
            status=400
        )

    image_data = render_product_share_image(part, image_format)

    response = HttpResponse(image_data, content_type="image/png")
    response["Content-Disposition"] = (
        f'inline; filename="dumara-{part.part_number}-{image_format}.png"'
    )
    response["Cache-Control"] = "public, max-age=3600"
    return response
