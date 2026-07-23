from django.apps import AppConfig

class MlConfig(AppConfig):
    name = 'src.services.ml'
    verbose_name = 'ml'
    default_auto_config = 'django.db.models.BigAutoField'

    def ready(self):
        import src.services.ml.signals