from django.urls import path
from . import views

app_name = 'agents'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('active/<int:assignment_id>/', views.active_delivery, name='active_delivery'),
    path('history/', views.history, name='history'),
    path('profile/', views.profile, name='profile'),

    # actions
    path('assign-order/<int:order_id>/', views.assign_order, name='assign_order'),
    path('assign/<int:order_id>/', views.assign_to_me, name='assign_to_me'),
    path('accept/<int:assignment_id>/', views.accept_assignment, name='accept_assignment'),
    path('pickup/<int:assignment_id>/', views.pick_up_assignment, name='pick_up_assignment'),
    path('complete/<int:assignment_id>/', views.complete_assignment, name='complete_assignment'),
]
