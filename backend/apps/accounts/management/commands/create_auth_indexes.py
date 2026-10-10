from django.core.management.base import BaseCommand
from apps.accounts.repository import ensure_user_indexes

class Command(BaseCommand):
    help = "Create the unique email index for authentication."

    def handle(self, *args, **options):
        ensure_user_indexes()
        self.stdout.write(self.style.SUCCESS("Authentication indexes created."))
