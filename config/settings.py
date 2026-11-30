# Imports
import os
from pathlib import Path

from celery.schedules import crontab
from django.utils.translation import gettext_lazy as _
from dotenv import load_dotenv
from import_export.formats.base_formats import CSV, XLSX

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only")
DEBUG = os.getenv("DEBUG", "False") == "True"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Configurazione prefisso URL per il deployment
# In produzione usa /fornitori, in sviluppo usa la root /
USE_FORNITORI_PREFIX = os.getenv("USE_FORNITORI_PREFIX", "False") == "True"
FORCE_SCRIPT_NAME = "/fornitori" if USE_FORNITORI_PREFIX else None

LANGUAGE_CODE = os.getenv("LANGUAGE_CODE", "it")
USE_I18N = os.getenv("USE_I18N", "True") == "True"
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Rome")
USE_TZ = os.getenv("USE_TZ", "True") == "True"

LANGUAGES = [
    ("it", _("Italiano")),
    ("en", _("English")),
    ("fr", _("Français")),
]

LOCALE_PATHS = [BASE_DIR / "locale"]

# App directory of the Django project
APPS_DIR = BASE_DIR / "vendor_management_system"


# CACHES
# -----------------------------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
        },
    },
}


# DATABASES
# -----------------------------------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "")
if DATABASE_URL.startswith("sqlite"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": DATABASE_URL.split("sqlite:///")[1],
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": os.getenv("DB_ENGINE"),
            "NAME": os.getenv("DB_NAME"),
            "USER": os.getenv("DB_USER"),
            "PASSWORD": os.getenv("DB_PASSWORD"),
            "HOST": os.getenv("DB_HOST"),
            "PORT": os.getenv("DB_PORT"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
            "CONN_MAX_AGE": 60,
        }
    }


# FABRIC_HUB (API DAB, sola lettura): anagrafica fornitori per la ricerca
# "lente" del form fornitore. Auth Entra ID client-credentials, vedi
# vendor_management_system/vendors/fabric_hub.py.
FABRICHUB_BASE_URL = os.getenv(
    "FABRICHUB_BASE_URL", "https://fulgardas.fulgard.com"
)
FABRICHUB_TENANT_ID = os.getenv("FABRICHUB_TENANT_ID", "")
FABRICHUB_CLIENT_ID = os.getenv("FABRICHUB_CLIENT_ID", "")
FABRICHUB_CLIENT_SECRET = os.getenv("FABRICHUB_CLIENT_SECRET", "")
# Vuoto -> api://<client_id>/.default
FABRICHUB_SCOPE = os.getenv("FABRICHUB_SCOPE", "")
FABRICHUB_API_ROLE = os.getenv("FABRICHUB_API_ROLE", "Reader")
FABRICHUB_SUPPLIERS_ENTITY = os.getenv(
    "FABRICHUB_SUPPLIERS_ENTITY", "Fornitori_CF"
)
FABRICHUB_CACHE_SECONDS = int(os.getenv("FABRICHUB_CACHE_SECONDS", "600"))
# Viste dei fornitori condivisi tra società (codice SAGE univoco e conti per
# società): ricerca "lente", sync e accorpamento dei fornitori.
FABRICHUB_SHARED_SUPPLIERS_ENTITY = os.getenv(
    "FABRICHUB_SHARED_SUPPLIERS_ENTITY", "v_suppliers"
)
FABRICHUB_SUPPLIER_COMPANIES_ENTITY = os.getenv(
    "FABRICHUB_SUPPLIER_COMPANIES_ENTITY", "v_supplier_companies"
)

# DATABASES["default"]["ATOMIC_REQUESTS"] = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# URLS
# -----------------------------------------------------------------------------
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"


# APPS
# -----------------------------------------------------------------------------
DJANGO_APPS = [
    "jazzmin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.admin",
    "django.forms",
]
THIRD_PARTY_APPS = [
    "django_celery_beat",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    "django_extensions",
    "drf_yasg",
    "import_export",
]
LOCAL_APPS = [
    "vendor_management_system.users",
    "vendor_management_system.core",
    "vendor_management_system.vendors",
    "vendor_management_system.purchase_orders",
    "vendor_management_system.historical_performances",
    "vendor_management_system.documents",  # ← NUOVO MODULO
    # Sezioni admin "Services"/"Vendor Professional Competences": solo
    # modelli proxy sui modelli reali di vendors (vedi services/models.py e
    # competences/models.py), nessuna tabella propria.
    "vendor_management_system.services",
    "vendor_management_system.competences",
    "vendor_management_system.portal",  # ← Portale fornitore
    # Sezione admin "Vendors - Analysis and Classification": stesso
    # pattern, un modello proxy su vendors.Vendor (vedi
    # vendors_analysis/models.py).
    "vendor_management_system.vendors_analysis",
    "vendor_management_system.subcontractors",
]
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# AUTHENTICATION
# -----------------------------------------------------------------------------
AUTH_USER_MODEL = "users.User"
AUTHENTICATION_BACKENDS = [
    "vendor_management_system.core.simple_ldap_backend.HybridAuthBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Abilita/disabilita autenticazione LDAP
LDAP_ENABLED = os.getenv("LDAP_ENABLED", "False") == "True"

# Dominio email richiesto agli utenti di gestione fornitore (primario e
# secondari, AIDEV-84).
VENDOR_MANAGER_EMAIL_DOMAIN = os.getenv(
    "VENDOR_MANAGER_EMAIL_DOMAIN", "fulgard.com"
)

# EMAIL
# -----------------------------------------------------------------------------
# Su test/prod l'app invia in SMTP a localhost:25, dove il Postfix della VM fa
# da relay autenticato verso Exchange Online (stesso schema di FApp): le
# credenziali stanno solo nel Postfix, mai qui. DEFAULT_FROM_EMAIL deve essere
# la casella con cui si autentica il relay o una su cui questa ha il permesso
# "Send As" (per SRM: albo.fornitori@fulgard.com), altrimenti Exchange
# rifiuta l'invio (554 SendAsDenied). In locale EMAIL_HOST/EMAIL_PORT puntano
# a Mailpit (docker-compose). Vedi env_example/.env.email.example.
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "25"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "False") == "True"
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False") == "True"
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "webmaster@localhost")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Se valorizzato (lista separata da virgole) TUTTE le email del progetto
# vengono dirottate a questi indirizzi invece che ai destinatari reali: da
# usare in locale/test per non scrivere ai fornitori veri. Vuoto in prod.
EMAIL_REDIRECT_TO = [
    addr.strip()
    for addr in os.getenv("EMAIL_REDIRECT_TO", "").split(",")
    if addr.strip()
]
# Validità del link d'invito al portale fornitori e del link di reset password.
PORTAL_INVITE_TIMEOUT_DAYS = int(os.getenv("PORTAL_INVITE_TIMEOUT_DAYS", "3"))
PASSWORD_RESET_TIMEOUT = (
    int(os.getenv("PASSWORD_RESET_TIMEOUT_HOURS", "24")) * 60 * 60
)
# URL pubblico del portale (es. https://fornitori.fulgard.com), usato per i
# link nelle email inviate fuori da una richiesta HTTP (task Celery). Se vuoto
# l'email non mostra il link al portale.
PORTAL_BASE_URL = os.getenv("PORTAL_BASE_URL", "").rstrip("/")
# Promemoria scadenze al fornitore: il primo parte alla soglia del tipo
# documento o del requisito (reminder_days_before), il secondo sempre a
# EXPIRY_REMINDER_SECOND_DAYS.
EXPIRY_REMINDER_SECOND_DAYS = 7

# Variabili lette anche quando LDAP è disabilitato: i comandi diagnostici
# (test_ldap*, vedi vendor_management_system/*/management/commands/) e il
# backend realmente usato (HybridAuthBackend/ldap3, sotto) le leggono con
# getattr()/fallback, quindi non serve il pacchetto python-ldap per averle.
LDAP_GROUP_ROLE_MAPPING = {
    "vms_administrators": "admin",
    "vms_backoffice": "bo_user",
    "vms_vendors": "vendor",
}
LDAP_USER_BASE_DN = os.getenv(
    "LDAP_USER_BASE_DN", "ou=users,dc=example,dc=com"
)
LDAP_GROUP_BASE_DN = os.getenv(
    "LDAP_GROUP_BASE_DN", "ou=groups,dc=example,dc=com"
)
LDAP_TLS_VALIDATE = os.getenv("LDAP_TLS_VALIDATE", "True") != "False"

# LDAP CONFIGURATION (solo se LDAP_ENABLED=True)
# -----------------------------------------------------------------------------
# python-ldap/django-auth-ldap richiedono compilazione nativa (OpenLDAP SDK),
# non disponibile su Windows nativo senza toolchain dedicata - vedi
# docs/PROJECT_OVERVIEW_AND_LOCAL_SETUP.md paragrafo 7.2. Importarli solo
# quando LDAP e' davvero abilitato evita di doverli installare per lavorare in
# locale (LDAP_ENABLED=False, il default di sviluppo). Le impostazioni
# AUTH_LDAP_* costruite qui sotto, in particolare, sono gia' dead code oggi:
# il backend realmente registrato in AUTHENTICATION_BACKENDS
# (HybridAuthBackend, sopra) usa ldap3 e legge
# AUTH_LDAP_SERVER_URI/BIND_DN/BIND_PASSWORD come semplici stringhe via
# getattr(), senza mai toccare gli oggetti LDAPSearch qui sotto.
if LDAP_ENABLED:
    import ldap
    from django_auth_ldap.config import ActiveDirectoryGroupType, LDAPSearch

    # Supporto per più formati di env vars: LDAP_SERVER/LDAP_PORT oppure
    # LDAP_SERVER_URI
    LDAP_SERVER = os.getenv("LDAP_SERVER")
    LDAP_PORT = os.getenv("LDAP_PORT")
    LDAP_USE_SSL = (
        os.getenv("USE_SSL", os.getenv("LDAP_USE_SSL", "False")) == "True"
    )

    # Costruisco l'URI se sono forniti server/porta; altrimenti prendo
    # LDAP_SERVER_URI
    if LDAP_SERVER:
        scheme = "ldaps" if LDAP_USE_SSL else "ldap"
        port = LDAP_PORT or ("636" if LDAP_USE_SSL else "389")
        AUTH_LDAP_SERVER_URI = os.getenv(
            "LDAP_SERVER_URI", f"{scheme}://{LDAP_SERVER}:{port}"
        )
    else:
        AUTH_LDAP_SERVER_URI = os.getenv(
            "LDAP_SERVER_URI", "ldap://ldap.example.com"
        )

    # Bind DN / password (supporta sia LDAP_USER/LDAP_PASSWORD che
    # LDAP_BIND_DN/LDAP_BIND_PASSWORD)
    AUTH_LDAP_BIND_DN = os.getenv(
        "LDAP_BIND_DN", os.getenv("LDAP_USER", "cn=admin,dc=example,dc=com")
    )
    AUTH_LDAP_BIND_PASSWORD = os.getenv(
        "LDAP_BIND_PASSWORD", os.getenv("LDAP_PASSWORD", "")
    )

    # StartTLS (usa LDAPS se LDAP_USE_SSL=True)
    AUTH_LDAP_START_TLS = os.getenv("LDAP_START_TLS", "False") == "True"

    # Se è richiesto disabilitare la validazione del certificato (es.
    # ambiente di test) usare LDAP_TLS_VALIDATE=False nel file .env. In
    # produzione lasciare True.
    if os.getenv("LDAP_TLS_VALIDATE", "True") in ("False", "false", "0"):
        # Disabilita la validazione del certificato per python-ldap
        try:
            ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_NEVER)
        except Exception:
            # Non bloccare l'avvio se l'opzione non è supportata dall'ambiente
            pass

    # Ricerca utenti
    AUTH_LDAP_USER_SEARCH = LDAPSearch(
        os.getenv("LDAP_USER_BASE_DN", "ou=users,dc=example,dc=com"),
        ldap.SCOPE_SUBTREE,
        os.getenv("LDAP_USER_FILTER", "(mail=%(user)s)"),
    )

    # Mappatura attributi utente
    AUTH_LDAP_USER_ATTR_MAP = {
        "name": "displayName",
        "email": "mail",
    }

    # Configurazione gruppi LDAP per Active Directory
    AUTH_LDAP_GROUP_SEARCH = LDAPSearch(
        os.getenv("LDAP_GROUP_BASE_DN", "ou=groups,dc=example,dc=com"),
        ldap.SCOPE_SUBTREE,
        "(objectClass=group)",
    )
    AUTH_LDAP_GROUP_TYPE = ActiveDirectoryGroupType()

    # Opzioni LDAP
    AUTH_LDAP_ALWAYS_UPDATE_USER = True
    AUTH_LDAP_FIND_GROUP_PERMS = True
    AUTH_LDAP_CACHE_TIMEOUT = 3600


# PASSWORDS
# -----------------------------------------------------------------------------
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",  # noqa: E501
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"  # noqa: E501
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"  # noqa: E501
    },
]


# MIDDLEWARE
# -----------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # corsheaders.middleware.CorsMiddleware deve stare subito dopo
    # SecurityMiddleware
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if USE_FORNITORI_PREFIX:
    # Inserisci il middleware personalizzato in posizione logica, dopo
    # CommonMiddleware
    MIDDLEWARE.insert(
        MIDDLEWARE.index("django.middleware.common.CommonMiddleware") + 1,
        "vendor_management_system.core.middleware.force_prefix.ForcePrefixMiddleware",
    )

IMPORT_EXPORT_FORMATS = [XLSX, CSV]  # ordine = priorità nel menu

# Campi massimi di un POST. La scheda fornitore con più righe di servizi
# superava il default (1000) e il server rispondeva 400 perdendo le modifiche.
# Deve restare sopra static/admin/js/vms_form_limits.js (maxFormFields): il
# browser blocca prima, qui c'è solo l'ultima rete di sicurezza.
DATA_UPLOAD_MAX_NUMBER_FIELDS = 3000

# STATIC
# -----------------------------------------------------------------------------
# Static & Media
STATIC_URL = "/fornitori/static/" if USE_FORNITORI_PREFIX else "/static/"
# 1) DOVE METTI I TUOI FILE SORGENTE (versionati in git)
STATICFILES_DIRS = [BASE_DIR / "static"]
# 2) DOVE FINISCONO I FILE RACCOLTI (NON versionare)
STATIC_ROOT = BASE_DIR / "staticfiles"


# MEDIA
# -----------------------------------------------------------------------------
MEDIA_ROOT = str(BASE_DIR / "media")
MEDIA_URL = "/fornitori/media/" if USE_FORNITORI_PREFIX else "/media/"


# TEMPLATES
# -----------------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR
            / "vendor_management_system"
            / "templates",  # ← IMPORTANTE
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "django.template.context_processors.tz",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Jazzmin configuration (controls admin look & icons)
JAZZMIN_SETTINGS = {
    "site_title": "VMS Admin",
    "site_header": "Vendor Management",
    "site_brand": "VMS",
    "welcome_sign": "Benvenuto nell'area amministrativa",
    "navigation_expanded": True,
    "copyright": "Fabio Bui - Fulgard",
    # Scrollbar verticale nelle liste di documents/services/competences.
    "custom_css": "admin/css/changelist_scroll.css",
    # Whether to display the side menu
    "show_sidebar": True,
    "default_icon_parents": "fas fa-folder-open",
    "default_icon_children": "fas fa-file-alt",
    "hide_apps": [
        "django_celery_beat",
        "purchase_orders",
        "historical_performances",
        "authtoken",
    ],
    # I modelli "vendors" qui sotto sono ora esposti anche (con altro nome/
    # URL) dalle sezioni "Services"/"Vendor Professional Competences" (vedi
    # vendor_management_system/services/ e /competences/, modelli proxy):
    # nascondiamo le voci originali per evitare doppioni nel menu, i
    # ModelAdmin restano registrati e funzionanti (usati anche dagli inline
    # nel form Vendor).
    "hide_models": [
        "vendors.vendorservice",
        "vendors.servicetype",
        "vendors.serviceset",
        "vendors.competence",
        "vendors.vendorcompetence",
        "vendors.competenceset",
        # Sezione "Back office portal": solo il link "Dashboard" (sotto),
        # il modello resta registrato solo per far esistere la sezione.
        "portal.vendorchangerequest",
        # Sezione "Vendors - Analysis and Classification": stesso motivo,
        # solo il link "Dashboard" (sotto) - vedi AIDEV-46.
        "vendors_analysis.vendoranalysissection",
        # Tecnici e mezzi/dotazioni compaiono nel gruppo "Vendors" (link
        # sotto), non come sezione a parte.
        "subcontractors.technician",
        "subcontractors.equipment",
    ],
    "topmenu_links": [
        {
            "name": "Vendors - Analysis and Classification",
            "url": "/vendors/dashboard/"
            if not USE_FORNITORI_PREFIX
            else "/fornitori/vendors/dashboard/",
            "icon": "fas fa-tachometer-alt",
        },
    ],
    "custom_links": {
        "vendors": [
            {
                "name": "Tecnici",
                "url": "admin:subcontractors_technician_changelist",
                "icon": "fas fa-hard-hat",
                "permissions": ["subcontractors.view_technician"],
            },
            {
                "name": "Mezzi/dotazioni",
                "url": "admin:subcontractors_equipment_changelist",
                "icon": "fas fa-truck-pickup",
                "permissions": ["subcontractors.view_equipment"],
            },
        ],
        "portal": [
            {
                "name": "Dashboard",
                "url": "/portale/backoffice/dashboard/"
                if not USE_FORNITORI_PREFIX
                else "/fornitori/portale/backoffice/dashboard/",
                "icon": "fas fa-tachometer-alt",
                "order": 0,
            }
        ],
        "vendors_analysis": [
            {
                "name": "Dashboard",
                "url": "/vendors/dashboard/"
                if not USE_FORNITORI_PREFIX
                else "/fornitori/vendors/dashboard/",
                "icon": "fas fa-tachometer-alt",
                "order": 0,
            }
        ],
    },
    "order_with_respect_to": [
        "vendors",
        "vendors.vendor",
        "vendors.category",
        "vendors.address",
        "vendors.evaluationcriterion",
        "vendors.vendorevaluation",
        "historical_performances",
        "documents",
        "services",
        "competences",
        "auth",
        "users",
        "portal",
        "vendors_analysis",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.group": "fas fa-user-shield",
        "authtoken.tokenproxy": "fas fa-key",
        "users.user": "fas fa-users",
        "core": "fas fa-cogs",
        "vendors": "fas fa-store",
        "purchase_orders.purchaseorder": "fas fa-shopping-cart",
        "historical_performances.historicalperformance": "fas fa-chart-line",
        "django_celery_beat.clockedschedule": "fas fa-clock",
        "django_celery_beat.crontabschedule": "fas fa-stopwatch",
        "django_celery_beat.intervalschedule": "fas fa-tachometer-alt",
        "django_celery_beat.periodictask": "fas fa-tasks",
        "django_celery_beat.solarschedule": "fas fa-sun",
        "vendors.vendor": "fas fa-truck",
        "vendors.category": "fas fa-tags",
        "vendors.address": "fas fa-map-marker-alt",
        "vendors.document": "fas fa-file-alt",
        "vendors.documenttype": "fas fa-file-signature",
        "vendors.qualificationtype": "fas fa-graduation-cap",
        "vendors.skill": "fas fa-tools",
        "vendors.competence": "fas fa-toolbox",
        "vendors.vendorcompetence": "fas fa-handshake",
        "vendors.evaluationcriterion": "fas fa-star-half-alt",
        "vendors.evaluation": "fas fa-star",
        "vendors.assessment": "fas fa-clipboard-check",
        "vendors.typology": "fas fa-shapes",
        "vendors.servicetype": "fas fa-concierge-bell",
        "vendors.typologyservice": "fas fa-layer-group",
        "vendors.vendorevaluation": "fas fa-star",
        # Icone uniformi tra i 3 gruppi di sezioni Documents/Services/
        # Competences, per famiglia di voce (stesso significato = stessa
        # icona): Catalogo (fa-concierge-bell, già di "Tipologie e
        # Servizi"), Registro (fa-handshake, già di "Registro Requisiti
        # professionali"), Set (fa-clipboard-list, già di "Set Requisiti
        # Professionali").
        "documents.document": "fas fa-handshake",
        "documents.documentcatalog": "fas fa-concierge-bell",
        "documents.documentset": "fas fa-clipboard-list",
        "documents.category": "fas fa-folder-tree",
        "vendors.contract": "fas fa-file-contract",
        "services": "fas fa-concierge-bell",
        "services.service": "fas fa-handshake",
        "services.servicecatalog": "fas fa-concierge-bell",
        "services.serviceset": "fas fa-clipboard-list",
        "competences": "fas fa-user-graduate",
        "competences.competence": "fas fa-handshake",
        "competences.competencecatalog": "fas fa-concierge-bell",
        "competences.competenceset": "fas fa-clipboard-list",
        "portal": "fas fa-building",
        "vendors_analysis": "fas fa-tachometer-alt",
    },
}


# FIXTURES
# -----------------------------------------------------------------------------
FIXTURE_DIRS = (str(BASE_DIR / "fixtures"),)


# SECURITY
# -----------------------------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# CSRF_TRUSTED_ORIGINS (obbligatorio da Django 4.0+ per richieste HTTPS)
CSRF_TRUSTED_ORIGINS = [
    f"https://{host.strip()}"
    for host in ALLOWED_HOSTS
    if host.strip() not in ("*", "localhost", "127.0.0.1")
] + [
    "http://localhost",
    "http://127.0.0.1",
]


# ADMIN
# -----------------------------------------------------------------------------
ADMIN_URL = "admin/"
ADMINS = [("""Fabio Bui""", "fabio-bui@fulgard.com")]
MANAGERS = ADMINS

# URL di autenticazione condizionali
if USE_FORNITORI_PREFIX:
    LOGIN_URL = "/fornitori/auth/login/"
    LOGIN_REDIRECT_URL = "/fornitori"
    LOGOUT_REDIRECT_URL = "/fornitori/auth/login/"
else:
    LOGIN_URL = "/auth/login/"
    LOGIN_REDIRECT_URL = "/"
    LOGOUT_REDIRECT_URL = "/auth/login/"

# LOGGING
# -----------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": (
                "%(levelname)s %(asctime)s %(module)s %(process)d "
                "%(thread)d %(message)s"
            ),
        },
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {"level": "INFO", "handlers": ["console"]},
}


# Celery
# -----------------------------------------------------------------------------
if USE_TZ:
    CELERY_TIMEZONE = TIME_ZONE
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_RESULT_EXTENDED = True
CELERY_RESULT_BACKEND_ALWAYS_RETRY = True
CELERY_RESULT_BACKEND_MAX_RETRIES = 10
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TASK_TIME_LIMIT = 5 * 60
CELERY_TASK_SOFT_TIME_LIMIT = 60
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_WORKER_SEND_TASK_EVENTS = True
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BEAT_SCHEDULE = {
    "record_historical_performance": {
        "task": "vendor_management_system.historical_performances.tasks.record_historical_performance",  # noqa: E501
        "schedule": crontab(hour="*/6"),  # Run every 6 hours
    },
    # Conti Embyon e stato attivo per società dalle viste FABRIC_HUB,
    # prima del sync qualifica (che usa il flag "attivo in Embyon").
    "sync_fabric_suppliers": {
        "task": "vendor_management_system.vendors.tasks.sync_fabric_suppliers_task",  # noqa: E501
        "schedule": crontab(hour=6, minute=0),  # Ogni giorno alle 6:00
    },
    # Prima dei promemoria: le scadenze del giorno declassano i fornitori.
    "sync_qualification_status": {
        "task": "vendor_management_system.vendors.tasks.sync_qualification_status_task",  # noqa: E501
        "schedule": crontab(hour=6, minute=30),  # Ogni giorno alle 6:30
    },
    "send_expiry_reminders": {
        "task": "vendor_management_system.vendors.tasks.send_expiry_reminders_task",  # noqa: E501
        "schedule": crontab(hour=7, minute=0),  # Ogni giorno alle 7:00
    },
}


# django-rest-framework
# -----------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "vendor_management_system.core.authentication.QueryParameterTokenAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}


# django-cors-headers
# -----------------------------------------------------------------------------
CORS_URLS_REGEX = r"^/api/.*$"

print("💡 USE_FORNITORI_PREFIX:", USE_FORNITORI_PREFIX)
print("💡 FORCE_SCRIPT_NAME:", FORCE_SCRIPT_NAME)
