from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from django.contrib.admin.models import LogEntry
from payments.models import LogHistoryModel
from django.contrib.auth.models import User as AuthUser, Group as AuthGroup, Permission as AuthPermission


class Command(BaseCommand):
    help = "Grant Admin App permissions (Users, Roles, Permissions, System_Logs, Activity_Tracking) and add user to 'Admin' group."

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, default='trenise', help='Username to grant permissions to (default: trenise)')

    @transaction.atomic
    def handle(self, *args, **options):
        username = options['username']
        User = get_user_model()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"User '{username}' not found."))
            return

        # Ensure staff so they can access /admin
        updated_fields = []
        if not user.is_staff:
            user.is_staff = True
            updated_fields.append('is_staff')
        if not user.is_active:
            user.is_active = True
            updated_fields.append('is_active')
        if updated_fields:
            user.save(update_fields=updated_fields)
            self.stdout.write(self.style.SUCCESS(f"Updated {username}: set {', '.join(updated_fields)}."))

        admin_group, _ = Group.objects.get_or_create(name='Admin')

        perms_to_add = set()

        # Users permissions
        # Use the project's actual User model for proper content type
        ct_user = ContentType.objects.get_for_model(User)
        perms_to_add.update(Permission.objects.filter(content_type=ct_user, codename__in=[
            'add_user', 'change_user', 'delete_user', 'view_user'
        ]))

        # Roles (Groups) permissions
        ct_group = ContentType.objects.get_for_model(AuthGroup)
        perms_to_add.update(Permission.objects.filter(content_type=ct_group, codename__in=[
            'add_group', 'change_group', 'delete_group', 'view_group'
        ]))

        # Permissions model permissions (CRUD)
        ct_perm = ContentType.objects.get_for_model(AuthPermission)
        perms_to_add.update(Permission.objects.filter(content_type=ct_perm, codename__in=[
            'add_permission', 'change_permission', 'delete_permission', 'view_permission'
        ]))

        # System_Logs (payments.LogHistoryModel) permissions
        ct_logs = ContentType.objects.get_for_model(LogHistoryModel)
        perms_to_add.update(Permission.objects.filter(content_type=ct_logs, codename__in=[
            'add_loghistorymodel', 'change_loghistorymodel', 'delete_loghistorymodel', 'view_loghistorymodel'
        ]))

        # Activity_Tracking (Django admin log) - view only
        ct_logentry = ContentType.objects.get_for_model(LogEntry)
        perms_to_add.update(Permission.objects.filter(content_type=ct_logentry, codename__in=[
            'view_logentry'
        ]))

        # Assign to Admin group
        added = 0
        for p in perms_to_add:
            if p not in admin_group.permissions.all():
                admin_group.permissions.add(p)
                added += 1
        if added:
            self.stdout.write(self.style.SUCCESS(f"Added {added} permissions to 'Admin' group."))
        else:
            self.stdout.write("No new permissions added to 'Admin' group (already up to date).")

        # Add user to Admin group
        if admin_group not in user.groups.all():
            user.groups.add(admin_group)
            self.stdout.write(self.style.SUCCESS(f"Added '{username}' to 'Admin' group."))
        else:
            self.stdout.write(f"User '{username}' is already in 'Admin' group.")

        self.stdout.write(self.style.SUCCESS("Permission grant complete."))
