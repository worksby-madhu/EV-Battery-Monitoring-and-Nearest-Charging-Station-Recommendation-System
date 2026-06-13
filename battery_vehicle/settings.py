from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY

SECRET_KEY = 'dev-secret-key'

DEBUG = True

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]



# APPLICATIONS

INSTALLED_APPS = [

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'monitoring',

]



# MIDDLEWARE

MIDDLEWARE = [

    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',

]



# URL CONFIG

ROOT_URLCONF = 'battery_vehicle.urls'



# TEMPLATES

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

            ],
        },
    },
]



# WSGI

WSGI_APPLICATION = 'battery_vehicle.wsgi.application'



# DATABASE

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',

        'NAME': BASE_DIR / 'db.sqlite3',
    }
}



# PASSWORD VALIDATION

AUTH_PASSWORD_VALIDATORS = []



# INTERNATIONALIZATION

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True



# STATIC FILES

STATIC_URL = 'static/'

STATICFILES_DIRS = [
    BASE_DIR / "static"
]



# DEFAULT PRIMARY KEY

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'



# LOGIN REDIRECT

LOGIN_URL = "/"

LOGIN_REDIRECT_URL = "/dashboard/"



# CSRF SETTINGS (fix CSRF issues)

CSRF_TRUSTED_ORIGINS = [

    "http://127.0.0.1:8000",
    "http://localhost:8000",

]

CSRF_COOKIE_SECURE = False

SESSION_COOKIE_SECURE = False