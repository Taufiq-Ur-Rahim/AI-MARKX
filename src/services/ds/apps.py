from django.apps import AppConfig


class DSConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "src.services.ds"
    verbose_name = "Data Science"

    def ready(self):
        # Keep the import hook for future DS signals; no signal handlers are
        # currently required by this module.
        from . import signals  # noqa: F401
