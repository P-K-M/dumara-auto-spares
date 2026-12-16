from django.urls import path

from django.contrib.auth import views as auth_views

from .views import (
    register_view,
    login_view,
    logout_view,
    dashboard_view,
    profile_view,
    order_detail_view,
)

urlpatterns = [

    path(
        'register/',
        register_view,
        name='register'
    ),

    path(
        'login/',
        login_view,
        name='login'
    ),

    path(
        'logout/',
        logout_view,
        name='logout'
    ),

    path(
        "profile/",
        profile_view,
        name="profile"
    ),

    path(
        "orders/<int:order_id>/",
        order_detail_view,
        name="order_detail"
    ),

    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='accounts/forgot_password.html'
        ),
        name='password_reset'
    ),

    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html'
        ),
        name='password_reset_done'
    ),

    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/password_reset_confirm.html'
        ),
        name='password_reset_confirm'
    ),

    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),

    path(
        "dashboard/",
        dashboard_view,
        name="account_dashboard"
    ),
]