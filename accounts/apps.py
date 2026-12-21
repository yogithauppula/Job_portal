from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Users & Profiles"

    def ready(self):
        # Register signal handlers for automatic profile creation
        import accounts.signals  # noqa: F401
