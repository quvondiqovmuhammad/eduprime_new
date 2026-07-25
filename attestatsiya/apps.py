from django.apps import AppConfig


class AttestatsiyaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'attestatsiya'

    def ready(self):
        # Import signals so they are registered when the app loads
        import attestatsiya.signals
