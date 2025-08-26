from django.urls import path
from . import views

urlpatterns = [
    path('create-checkout-session/', views.create_checkout_session, name='create_checkout_session'),
    path('qr-checkout/', views.create_checkout_session_qr, name='create_checkout_session_qr'),
    path('session-status/', views.session_status, name='session_status'),
    path('success/', views.payment_success, name='payment_success'),
    path('cancelled/', views.payment_cancelled, name='payment_cancelled'),
    # Stripe webhook
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
]
