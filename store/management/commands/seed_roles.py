from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

GROUPS = [
    "Admin",
    "Vendor",
    "Agent",
    "Staff",
    "Logistics",
    "Warehouse",
]

class Command(BaseCommand):
    help = "Create default user Groups (Admin, Vendor, Agent, Staff, Logistics, Warehouse)."

    def handle(self, *args, **options):
        created = []
        existing = []
        for name in GROUPS:
            grp, was_created = Group.objects.get_or_create(name=name)
            if was_created:
                created.append(name)
            else:
                existing.append(name)

        self.stdout.write(self.style.SUCCESS(
            f"Groups ensured. Created: {created or 'None'}; Existing: {existing or 'None'}"
        ))

        # Note: Assigning detailed model permissions varies by business rules.
        # Keep minimal now; admins can configure via Django Admin.
        # Example skeleton (commented out):
        # try:
        #     from store.models import Product
        #     ct = ContentType.objects.get_for_model(Product)
        #     view_perm = Permission.objects.get(codename='view_product', content_type=ct)
        #     change_perm = Permission.objects.get(codename='change_product', content_type=ct)
        #     vendor_group = Group.objects.get(name='Vendor')
        #     vendor_group.permissions.add(view_perm, change_perm)
        # except Exception:
        #     pass

        self.stdout.write(self.style.WARNING(
            "No model permissions assigned by default. Adjust as needed in Admin or extend this command."
        ))
