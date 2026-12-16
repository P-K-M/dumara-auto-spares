from django.urls import path

from . import views
from .ai import views as ai_views


# =========================================================
# APP NAME
# =========================================================

app_name = "parts"


# =========================================================
# PAGE ROUTES
# =========================================================

page_patterns = [

    path(
        '',
        views.home,
        name='home'
    ),

    path(
        'shop/',
        views.shop_view,
        name='shop'
    ),

    path(
        'request-part/',
        views.request_part,
        name='request_part'
    ),

    path(
        "request-part/success/<str:request_number>/",
        views.request_submitted,
        name="request_submitted",
    ),

    path(
        "shop-by-vehicle/",
        views.shop_by_vehicle_view,
        name="shop_by_vehicle"
    ),

    path(
        'search/',
        views.search_results_view,
        name='search_results'
    ),

    path(
        'category/<slug:slug>/',
        views.category_view,
        name='category'
    ),

    path(
        'part/<str:part_number>/',
        views.part_detail,
        name='part_detail'
    ),


    path(
        'part/<str:part_number>/share-image/',
        views.product_share_image,
        name='product_share_image'
    ),

    path(
        'cart/',
        views.view_cart,
        name='cart'
    ),

    path(
        'checkout/',
        views.checkout,
        name='checkout'
    ),

    path(
        'contact/',
        views.contact_page,
        name='contact'
    ),

    path(
        'my-orders/',
        views.my_orders_page,
        name='my_orders'
    ),

    path(
        'track-order/',
        views.track_order_page,
        name='track_order'
    ),

    path(
        "faqs/",
        views.faqs,
        name="faqs",
    ),

    path(
        "returns/",
        views.returns_policy,
        name="returns_policy",
    ),

    path(
        "privacy/",
        views.privacy_policy,
        name="privacy_policy",
    ),

    path(
        "terms/",
        views.terms,
        name="terms",
    ),

    path(
        "shipping/",
        views.shipping_policy,
        name="shipping_policy",
    ),

    path(
        "dashboard/",
        views.dashboard,
        name="dashboard",
    ),

    path(
        "garage/",
        views.garage,
        name="garage",
    ),

    path(
        "garage/add/",
        views.add_vehicle,
        name="add_vehicle",
    ),

    path(
        "wishlist/",
        views.wishlist,
        name="wishlist",
    ),

    path(
        "garage/<int:pk>/edit/",
        views.edit_vehicle,
        name="edit_vehicle",
    ),

    path(
        "garage/<int:pk>/delete/",
        views.delete_vehicle,
        name="delete_vehicle",
    ),

]


# =========================================================
# SEARCH + FILTER API ROUTES
# =========================================================

search_api_patterns = [

    path(
        'api/search/',
        views.ajax_search_parts,
        name='search_parts'
    ),

    path(
        'api/categories/',
        views.get_categories,
        name='get_categories'
    ),

]


# =========================================================
# VEHICLE FILTER API ROUTES
# =========================================================

vehicle_api_patterns = [

    path(
        'api/makes/',
        views.get_makes,
        name='get_makes'
    ),

    path(
        'api/models/',
        views.get_models,
        name='get_models'
    ),

    path(
        'api/years/',
        views.get_years,
        name='get_years'
    ),

    path(
        'api/engines/',
        views.get_engines,
        name='get_engines'
    ),

]


# =========================================================
# CART API ROUTES
# =========================================================

cart_api_patterns = [

    path(
        'api/cart/count/',
        views.cart_count,
        name='cart_count'
    ),

    path(
        'api/cart/add/',
        views.add_to_cart,
        name='add_to_cart'
    ),

    path(
        'api/cart/remove/',
        views.remove_from_cart,
        name='remove_from_cart'
    ),

    path(
        'api/cart/update/',
        views.update_cart,
        name='update_cart'
    ),

    path(
        'api/cart/clear/',
        views.clear_cart,
        name='clear_cart'
    ),

]


# =========================================================
# PAYMENT + ORDER API ROUTES
# =========================================================

payment_api_patterns = [

    path(
        'api/pay/',
        views.process_payment,
        name='process_payment'
    ),

    path(
        'api/cancel-order/',
        views.cancel_order,
        name='cancel_order'
    ),

    path(
        'api/track-order/',
        views.track_order_api,
        name='track_order_api'
    ),

    path(
        'payment-status/',
        views.payment_status_page,
        name='payment_status'
    ),

    path(
        'order-success/<int:order_id>/',
        views.order_success,
        name='order_success'
    ),

    path(
        "garage/<int:pk>/browse/",
        views.browse_vehicle_parts,
        name="browse_vehicle_parts",
    ),

]

# =========================================================
# DELIVERY + STATION ROUTES
# =========================================================

delivery_api_patterns = [

    path(
        'api/stations/',
        views.get_stations,
        name='get_stations'
    ),

]


# =========================================================
# WEBHOOK ROUTES
# =========================================================

webhook_patterns = [

    path(
        'webhooks/mpesa/callback/',
        views.mpesa_callback,
        name='mpesa_callback'
    ),

]


# =========================================================
# LEGACY / AJAX ROUTES
# =========================================================

legacy_patterns = [

    path(
        'ajax/search-parts/',
        views.ajax_search_parts,
        name='ajax_search_parts'
    ),

]


# =========================================================
# =========================================================
# DUMARA AI API ROUTES
# =========================================================

ai_api_patterns = [
    path("api/ai/chat/", ai_views.chat, name="ai_chat"),
    path(
        "api/ai/catalogue-search/",
        ai_views.catalogue_search,
        name="ai_catalogue_search",
    ),
]


# FINAL URLPATTERNS
# =========================================================

urlpatterns = (

    page_patterns +

    search_api_patterns +

    ai_api_patterns +

    vehicle_api_patterns +

    cart_api_patterns +

    payment_api_patterns +

    delivery_api_patterns +

    webhook_patterns +

    legacy_patterns

)
