from django.urls import path
from . import views

app_name = 'ai'

urlpatterns = [
    path('chat/', views.chat_view, name='chat'),
    path('chat/api/', views.chat_api, name='chat_api'),
    path('gptchat/', views.gpt_chat_api, name='gpt_chat_api'),
    path('recipe-suggestion/', views.recipe_suggestion_api, name='recipe_suggestion_api'),
    path('order-assistance/', views.order_assistance_api, name='order_assistance_api'),
    path('grocery-tips/', views.grocery_tips_api, name='grocery_tips_api'),
    path('chat-history/', views.chat_history, name='chat_history'),
    path('chat-session/<str:session_id>/', views.chat_session_detail, name='chat_session_detail'),
]