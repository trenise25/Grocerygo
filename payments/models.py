from django.db import models

class PaymentEvent(models.Model):
    source = models.CharField(max_length=20, default='stripe')  # e.g., 'stripe', 'paypal'
    event_id = models.CharField(max_length=100, unique=True)
    event_type = models.CharField(max_length=100)
    livemode = models.BooleanField(default=False)
    request_id = models.CharField(max_length=100, blank=True)
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.source}:{self.event_type}:{self.event_id}"


# Lightweight audit log for key operations
class LogHistoryModel(models.Model):
    log_username = models.CharField(max_length=50)
    log_prod_code = models.IntegerField(default=100)
    log_item_name = models.CharField(max_length=100)
    log_operation_type = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str((
            self.log_prod_code,
            self.log_username,
            self.log_item_name,
            self.log_operation_type,
        ))


class ProcessedCheckoutSession(models.Model):
    """Tracks processed Stripe Checkout sessions to ensure idempotency.
    When payment_success is called with the same session_id multiple times
    (e.g., QR poll redirect and Checkout success_url), we only process once.
    """
    session_id = models.CharField(max_length=100, unique=True)
    # Optional: link to created order by order_number string to avoid cross-app FK.
    order_number = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"ProcessedSession({self.session_id})"
