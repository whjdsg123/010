from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class NotificationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'notifications'
    verbose_name = _('消息通知管理')

    def ready(self):
        try:
            import notifications.services
        except ImportError:
            pass
