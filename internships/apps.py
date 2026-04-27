from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class InternshipsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'internships'
    verbose_name = _('实习管理')

    def ready(self):
        try:
            from internship_management import signals
        except ImportError:
            pass
        
        try:
            import internships.services
        except ImportError:
            pass
