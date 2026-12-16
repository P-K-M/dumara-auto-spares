from pathlib import Path
from decouple import config


# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# =========================================================
# SECURITY
# =========================================================

SECRET_KEY = config('SECRET_KEY')

# IMPORTANT:
# Set DEBUG=True in your .env during development
DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='localhost,127.0.0.1',
).split(',')

CSRF_TRUSTED_ORIGINS = [
    'https://dumara.co.ke',
    'https://www.dumara.co.ke',
]

# =========================================================
# APPLICATIONS
# =========================================================

INSTALLED_APPS = [

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'parts.apps.PartsConfig',
    'accounts',
]


# =========================================================
# MIDDLEWARE
# =========================================================

MIDDLEWARE = [

    'django.middleware.security.SecurityMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# =========================================================
# URL CONFIG
# =========================================================

ROOT_URLCONF = 'autoSpares.urls'


# =========================================================
# TEMPLATES
# =========================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        'DIRS': [BASE_DIR / 'templates'],

        'APP_DIRS': True,

        'OPTIONS': {
            'context_processors': [

                'django.template.context_processors.debug',

                'django.template.context_processors.request',

                'django.contrib.auth.context_processors.auth',

                'django.contrib.messages.context_processors.messages',

                'parts.context_processors.vehicle_makes',

                # IMPORTANT:
                # Makes MEDIA_URL available inside templates
                'django.template.context_processors.media',

                # GLOBAL PRODUCT CATEGORIES
                'parts.context_processors.global_categories',
            ],
        },
    },
]


# =========================================================
# WSGI
# =========================================================

WSGI_APPLICATION = 'autoSpares.wsgi.application'


# =========================================================
# DATABASE
# =========================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# =========================================================
# PASSWORD VALIDATION
# =========================================================

AUTH_PASSWORD_VALIDATORS = []

AUTHENTICATION_BACKENDS = [

    'accounts.backends.EmailBackend',

    'django.contrib.auth.backends.ModelBackend',
]

# =========================================================
# INTERNATIONALIZATION
# =========================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Nairobi'

USE_I18N = True

USE_TZ = True


# =========================================================
# STATIC FILES
# =========================================================

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static'
]

STATIC_ROOT = BASE_DIR / 'staticfiles'


# =========================================================
# MEDIA FILES
# =========================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# =========================================================
# DEFAULT PRIMARY KEY
# =========================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# =========================================================
# CSRF
# =========================================================

CSRF_COOKIE_HTTPONLY = False


# =========================================================
# EMAIL CONFIG
# =========================================================

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

EMAIL_HOST = config('EMAIL_HOST')

EMAIL_PORT = config(
    'EMAIL_PORT',
    default=465,
    cast=int,
)

EMAIL_USE_SSL = config(
    'EMAIL_USE_SSL',
    default=True,
    cast=bool,
)

EMAIL_USE_TLS = False

EMAIL_HOST_USER = config('EMAIL_HOST_USER')

EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')

DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

ADMIN_EMAIL = config('ADMIN_EMAIL')

# =========================================================
# COMPANY INFORMATION
# =========================================================

COMPANY_NAME = config("COMPANY_NAME")

COMPANY_PHONE = config("COMPANY_PHONE")

COMPANY_LOCATION = config("COMPANY_LOCATION")

COMPANY_WEBSITE = config("COMPANY_WEBSITE")


# =========================================================
# M-PESA CONFIG
# =========================================================

MPESA_KEY = config('MPESA_KEY')

MPESA_SECRET = config('MPESA_SECRET')

MPESA_SHORTCODE = config('MPESA_SHORTCODE')

MPESA_PASSKEY = config('MPESA_PASSKEY')

MPESA_CALLBACK_URL = config(
    'MPESA_CALLBACK_URL'
)