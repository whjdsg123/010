from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class EmploymentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'employment'
    verbose_name = _('就业成果管理')

    def ready(self):
        try:
            import employment.services
        except ImportError:
            pass
