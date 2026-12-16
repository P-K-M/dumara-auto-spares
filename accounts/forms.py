from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from .models import UserProfile


class RegisterForm(forms.ModelForm):

    password1 = forms.CharField(
        widget=forms.PasswordInput()
    )

    password2 = forms.CharField(
        widget=forms.PasswordInput()
    )

    class Meta:

        model = User

        fields = (
            'first_name',
            'last_name',
            'email',
        )

    def clean_email(self):

        email = self.cleaned_data['email']

        if User.objects.filter(email=email).exists():

            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def clean(self):

        cleaned_data = super().clean()

        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 != password2:

            raise forms.ValidationError(
                "Passwords do not match."
            )

        return cleaned_data


class LoginForm(AuthenticationForm):

    username = forms.EmailField(
        label="Email Address"
    )

    password = forms.CharField(
        widget=forms.PasswordInput()
    )

class ProfileForm(forms.ModelForm):

    first_name = forms.CharField(
        max_length=150
    )

    last_name = forms.CharField(
        max_length=150
    )

    email = forms.EmailField()

    phone = forms.CharField(
        required=False
    )

    class Meta:

        model = UserProfile

        fields = [
            "phone"
        ]

    def __init__(
        self,
        *args,
        **kwargs
    ):

        user = kwargs.pop("user")

        super().__init__(
            *args,
            **kwargs
        )

        self.fields["first_name"].initial = (
            user.first_name
        )

        self.fields["last_name"].initial = (
            user.last_name
        )

        self.fields["email"].initial = (
            user.email
        )