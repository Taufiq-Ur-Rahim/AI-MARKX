from django.apps import AppConfig

class DSConfig(AppConfig):
    name = 'src.services.ds'
    verbose_name = 'ds'
    default_auto_config = 'django.db.models.BigAutoField'

    def ready(self):
        import src.services.ds.signals