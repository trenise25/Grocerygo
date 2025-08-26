# store/management/commands/check_settings.py

from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = 'Checks the Cloudinary settings from the settings.py file'

    def handle(self, *args, **options):
        self.stdout.write("--- Checking Cloudinary Settings ---")
        
        try:
            # Check for the dictionary method first
            config = settings.CLOUDINARY_STORAGE
            self.stdout.write(self.style.SUCCESS("Found CLOUDINARY_STORAGE setting!"))
            api_key = config.get('API_KEY')
            
            if api_key:
                self.stdout.write(self.style.SUCCESS(f"API_KEY is: {api_key}"))
            else:
                self.stdout.write(self.style.ERROR("API_KEY is missing from the dictionary!"))

        except AttributeError:
            self.stdout.write(self.style.WARNING("CLOUDINARY_STORAGE setting not found. Checking environment variable..."))
            # Check for the environment variable method
            import os
            url = os.environ.get('CLOUDINARY_URL')
            if url:
                self.stdout.write(self.style.SUCCESS(f"Found CLOUDINARY_URL environment variable!"))
            else:
                self.stdout.write(self.style.ERROR("No Cloudinary configuration found at all!"))
        
        self.stdout.write("--- Check Complete ---")