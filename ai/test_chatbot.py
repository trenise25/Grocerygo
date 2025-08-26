#!/usr/bin/env python
"""
Simple test script for the GroceryGo chatbot functionality.
This script tests the basic chatbot responses without requiring the full Django setup.
"""

import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'grocerygo.settings')

import django
django.setup()

from ai.chatbot_service import GroceryChatbot

def test_chatbot():
    """Test the chatbot functionality"""
    print("🤖 Testing GroceryGo AI Assistant...")
    print("=" * 50)
    
    # Initialize chatbot
    chatbot = GroceryChatbot()
    
    # Test basic response
    print("\n1. Testing basic response:")
    response = chatbot.get_response("Hello, can you help me with grocery shopping?")
    print(f"Response: {response}")
    
    # Test recipe suggestion
    print("\n2. Testing recipe suggestion:")
    recipe_response = chatbot.get_recipe_suggestion(
        ingredients=["chicken", "rice", "tomatoes"],
        dietary_preferences="healthy",
        cuisine_type="Asian"
    )
    print(f"Recipe Response: {recipe_response}")
    
    # Test order assistance
    print("\n3. Testing order assistance:")
    order_response = chatbot.get_order_assistance("How do I track my order?")
    print(f"Order Assistance: {order_response}")
    
    # Test grocery tips
    print("\n4. Testing grocery tips:")
    tips_response = chatbot.get_grocery_tips("meal planning")
    print(f"Grocery Tips: {tips_response}")
    
    print("\n✅ Chatbot test completed successfully!")

if __name__ == "__main__":
    test_chatbot() 