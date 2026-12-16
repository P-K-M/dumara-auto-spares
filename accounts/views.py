from django.shortcuts import render
from django.shortcuts import redirect

from django.contrib.auth import (
    authenticate,
    login,
    logout
)

from django.contrib import messages

from django.contrib.auth.models import User

from .forms import (
    RegisterForm,
    LoginForm
)

from django.contrib.auth.decorators import login_required

from parts.models import Order

from .forms import ProfileForm

from .models import UserProfile

from django.shortcuts import (
    render,
    get_object_or_404
)

@login_required
def dashboard_view(request):

    orders = Order.objects.filter(
        user=request.user
    )

    total_orders = orders.count()

    pending_orders = orders.filter(
        status__in=[
            "PENDING",
            "CONFIRMED",
            "PROCESSING"
        ]
    ).count()

    completed_orders = orders.filter(
        status="DELIVERED"
    ).count()

    recent_orders = orders.order_by(
        "-created_at"
    )[:5]

    context = {

        "total_orders": total_orders,

        "pending_orders": pending_orders,

        "completed_orders": completed_orders,

        "recent_orders": recent_orders,
    }

    return render(
        request,
        "parts/dashboard.html",
        context
    )

@login_required
def profile_view(request):

    profile, created = (
        UserProfile.objects.get_or_create(
            user=request.user
        )
    )

    if request.method == "POST":

        form = ProfileForm(
            request.POST,
            instance=profile,
            user=request.user
        )

        if form.is_valid():

            request.user.first_name = (
                form.cleaned_data["first_name"]
            )

            request.user.last_name = (
                form.cleaned_data["last_name"]
            )

            request.user.email = (
                form.cleaned_data["email"]
            )

            request.user.save()

            form.save()

            messages.success(
                request,
                "Profile updated successfully."
            )

            return redirect(
                "profile"
            )

    else:

        form = ProfileForm(
            instance=profile,
            user=request.user
        )

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form
        }
    )

@login_required
def my_orders_view(request):

    orders = Order.objects.filter(
        user=request.user
    )

    return render(
        request,
        "accounts/my_orders.html",
        {
            "orders": orders
        }
    )

@login_required
def order_detail_view(
    request,
    order_id
):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(
        request,
        "accounts/order_detail.html",
        {
            "order": order
        }
    )

def register_view(request):

    if request.user.is_authenticated:

        return redirect('/')

    form = RegisterForm()

    if request.method == 'POST':

        form = RegisterForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data['email']

            user = User(
                username=email,
                email=email,
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name']
            )

            user.set_password(
                form.cleaned_data['password1']
            )

            user.save()

            authenticated_user = authenticate(
                request,
                username=email,
                password=form.cleaned_data['password1']
            )

            login(
                request,
                authenticated_user
            )

            messages.success(
                request,
                'Account created successfully.'
            )

            return redirect('/')

    return render(
        request,
        'accounts/register.html',
        {
            'form': form
        }
    )

def login_view(request):

    if request.user.is_authenticated:

        return redirect('/')

    form = LoginForm()

    if request.method == 'POST':

        form = LoginForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            email = form.cleaned_data['username']

            password = form.cleaned_data['password']

            user = authenticate(
                request,
                username=email,
                password=password
            )

            if user:

                login(request, user)

                messages.success(
                    request,
                    'Welcome back.'
                )

                return redirect('/')

    return render(
        request,
        'accounts/login.html',
        {
            'form': form
        }
    )

def logout_view(request):

    logout(request)

    messages.success(
        request,
        'Logged out successfully.'
    )

    return redirect('/')