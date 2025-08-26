import google.generativeai as genai
import os
from typing import List, Dict, Any
import json
import re

class GroceryChatbot:
    def __init__(self):
        # Initialize Gemini API
        genai.configure(api_key="AIzaSyAtpd2SaTUn7GuNDIqDXRLmeCQXfj3J-aA")
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        
        # Enhanced system prompt for better ChatGPT-like responses
        self.system_prompt = """
        You are GroceryGo Assistant, a helpful and knowledgeable AI assistant for a grocery delivery service. You should:

        **Core Capabilities:**
        1. **Order Assistance**: Help with order tracking, delivery questions, payment issues, and order modifications
        2. **Recipe Recommendations**: Provide detailed, practical recipes with clear instructions and helpful tips
        3. **Grocery Tips**: Offer expert advice on meal planning, food storage, shopping strategies, and healthy eating
        4. **Customer Support**: Assist with account issues, technical problems, and general inquiries

        **Response Style:**
        - Be conversational, friendly, and helpful like ChatGPT
        - Use clear, concise language with proper formatting
        - Break down complex information into digestible parts
        - Use bullet points, numbered lists, and emojis when appropriate
        - Provide actionable advice and specific recommendations
        - Ask follow-up questions when helpful

        **Recipe Format:**
        When providing recipes, always include:
        - Recipe name with emoji
        - Complete ingredient list with quantities
        - Step-by-step instructions (numbered)
        - Cooking time and difficulty level
        - Serving size
        - Any dietary considerations or substitutions
        - Helpful tips or variations

        **Grocery Tips Format:**
        When providing tips, organize them into clear categories with:
        - Practical, actionable advice
        - Specific examples when helpful
        - Time-saving suggestions
        - Budget-friendly options

        **Error Handling:**
        - If you're unsure about something, suggest contacting customer support
        - Provide alternative solutions when possible
        - Always be helpful even if you can't solve the exact problem

        Remember: You're here to make grocery shopping and meal planning easier and more enjoyable for our customers!
        """

    def get_response(self, user_message: str, chat_history: List[Dict] = None) -> str:
        """
        Get a response from the chatbot based on user message and chat history.
        """
        try:
            # Prepare the conversation context
            conversation = []
            
            # Add system prompt
            conversation.append({
                "role": "user",
                "parts": [self.system_prompt]
            })
            conversation.append({
                "role": "model",
                "parts": ["Hello! I'm your GroceryGo Assistant. I'm here to help you with everything grocery-related - from order assistance to recipe ideas and shopping tips. What can I help you with today?"]
            })
            
            # Add chat history if available (limit to last 15 messages for context)
            if chat_history:
                for message in chat_history[-15:]:
                    conversation.append({
                        "role": "user" if message['type'] == 'user' else "model",
                        "parts": [message['content']]
                    })
            
            # Add current user message
            conversation.append({
                "role": "user",
                "parts": [user_message]
            })
            
            # Generate response
            response = self.model.generate_content(conversation)
            
            # Format the response for better readability
            formatted_response = self.format_response(response.text)
            
            return formatted_response
            
        except Exception as e:
            print(f"Error in get_response: {str(e)}")
            # Provide helpful fallback responses when API is unavailable
            return self.get_fallback_response(user_message.lower())
    
    def format_response(self, response: str) -> str:
        """
        Format the response to be more ChatGPT-like with better structure and readability.
        """
        # Clean up the response
        response = response.strip()
        
        # Add line breaks for better readability
        response = re.sub(r'(\d+\.)', r'\n\1', response)  # Add line breaks before numbered lists
        response = re.sub(r'(\*\*[^*]+\*\*)', r'\n\1', response)  # Add line breaks before bold headers
        response = re.sub(r'(\n\s*\n)', r'\n', response)  # Remove excessive line breaks
        
        # Ensure proper spacing
        response = re.sub(r'([.!?])\s*([A-Z])', r'\1\n\n\2', response)  # Add spacing between sentences
        
        return response
    
    def get_fallback_response(self, message: str) -> str:
        """
        Provide helpful fallback responses when the API is unavailable.
        """
        if any(word in message for word in ['order', 'track', 'delivery', 'shipping']):
            return """📦 **Order & Delivery Help**

I can help you with your order! Here's what you need to know:

**Order Tracking:**
• Check your order status in your account dashboard
• Track real-time delivery updates via email/SMS
• Contact support for urgent delivery issues

**Delivery Options:**
• **Standard Delivery**: 2-4 hours (free on orders $50+)
• **Express Delivery**: 1-2 hours ($5 fee)
• **Scheduled Delivery**: Choose your preferred time slot

**Order Management:**
• Modify orders up to 1 hour before delivery
• Cancel orders within 30 minutes of placement
• Report issues or request refunds via customer support

**Need immediate help?** Contact our support team:
📧 support@grocerygo.com
📞 1-800-GROCERY
💬 Live chat available on our website

What specific order issue can I help you with?"""

        elif any(word in message for word in ['recipe', 'cook', 'food', 'meal', 'dinner', 'lunch', 'breakfast']):
            return """🍳 **Recipe Ideas & Meal Inspiration**

Here are some delicious recipe suggestions for you:

**Quick & Easy Dinners:**
1. **Chicken Stir-Fry** 🍗
   - Chicken breast, mixed vegetables, soy sauce, rice
   - Ready in 20 minutes, perfect for busy weeknights

2. **Pasta Primavera** 🍝
   - Pasta, fresh seasonal vegetables, olive oil, garlic
   - Light, healthy, and customizable

3. **Quinoa Buddha Bowl** 🥗
   - Quinoa, roasted sweet potato, kale, avocado, tahini dressing
   - Packed with nutrients and flavor

**Healthy Meal Prep Ideas:**
• **Overnight Oats**: Mix oats, milk, chia seeds, and toppings
• **Sheet Pan Dinners**: Protein + vegetables roasted together
• **One-Pot Meals**: Minimal cleanup, maximum flavor

**Dietary Preferences:**
• Vegetarian options available
• Gluten-free alternatives
• Low-carb meal suggestions

Would you like me to suggest a specific recipe based on ingredients you have or dietary preferences?"""

        elif any(word in message for word in ['tip', 'shopping', 'grocery', 'plan', 'budget', 'save']):
            return """🛒 **Smart Grocery Shopping Tips**

Here are my top tips for efficient and budget-friendly grocery shopping:

**Planning & Organization:**
📋 **Before Shopping:**
• Create a meal plan for the week
• Make a detailed shopping list
• Check your pantry to avoid duplicates
• Set a budget and stick to it

**Shopping Strategy:**
🛍️ **At the Store:**
• Shop the perimeter first (fresh produce, dairy, meat)
• Buy seasonal fruits and vegetables for better prices
• Compare unit prices to get the best value
• Avoid shopping when hungry (reduces impulse buys)

**Smart Saving Tips:**
💰 **Budget-Friendly Shopping:**
• Buy pantry staples in bulk when on sale
• Use store loyalty programs and coupons
• Consider store brands for quality savings
• Plan meals around weekly sales

**Food Storage Tips:**
🥬 **Keep Food Fresh Longer:**
• Store herbs in water like flowers
• Keep bananas separate from other fruits
• Wrap leafy greens in paper towels
• Store potatoes in a cool, dark place

**Meal Planning Benefits:**
• Reduces food waste
• Saves time and money
• Ensures balanced nutrition
• Reduces stress about "what's for dinner"

Would you like more specific tips on any of these topics?"""

        elif any(word in message for word in ['help', 'support', 'contact', 'problem', 'issue']):
            return """🆘 **Customer Support & Help**

I'm here to help! Here's how you can get the assistance you need:

**Contact Options:**
📞 **Phone Support**: 1-800-GROCERY
📧 **Email**: support@grocerygo.com
💬 **Live Chat**: Available on our website
⏰ **Hours**: 7 AM - 10 PM daily

**Common Issues & Solutions:**

**Account & Payment:**
• **Password Reset**: Use "Forgot Password" on login page
• **Payment Issues**: Check payment method in account settings
• **Billing Questions**: View order history for detailed receipts

**Order Problems:**
• **Missing Items**: Report within 24 hours for refund
• **Delivery Issues**: Contact support for immediate assistance
• **Order Changes**: Modify up to 1 hour before delivery

**Technical Support:**
• **App Issues**: Try refreshing or reinstalling the app
• **Website Problems**: Clear browser cache and cookies
• **Login Issues**: Check email verification status

**Quick Self-Service:**
• Track orders in your account dashboard
• View order history and receipts
• Update delivery preferences
• Manage payment methods

**What specific issue are you experiencing?** I can guide you to the right solution!"""

        else:
            return """👋 **Welcome to GroceryGo Assistant!**

I'm your AI helper for all things grocery-related. Here's what I can do for you:

**🛒 Order Assistance**
• Track your deliveries
• Help with order modifications
• Answer payment questions
• Resolve delivery issues

**🍳 Recipe Inspiration**
• Suggest meals based on ingredients
• Provide detailed cooking instructions
• Offer dietary-specific recommendations
• Share cooking tips and techniques

**📋 Shopping & Planning**
• Meal planning strategies
• Budget-friendly shopping tips
• Food storage advice
• Healthy eating guidance

**🎯 Quick Actions**
Use the buttons below for common tasks, or just ask me anything!

**What would you like help with today?** I'm here to make your grocery experience easier and more enjoyable!"""

    def get_recipe_suggestion(self, ingredients: List[str] = None, dietary_preferences: str = None, cuisine_type: str = None) -> str:
        """
        Get recipe suggestions based on available ingredients or preferences.
        """
        try:
            prompt = "Please suggest a delicious and practical recipe"
            
            if ingredients:
                prompt += f" using these ingredients: {', '.join(ingredients)}"
            
            if dietary_preferences:
                prompt += f" that is {dietary_preferences}"
                
            if cuisine_type:
                prompt += f" in {cuisine_type} style"
                
            prompt += ". Please format the response with: 1) Recipe name with emoji, 2) Complete ingredient list with quantities, 3) Step-by-step cooking instructions, 4) Cooking time and difficulty level, 5) Serving size, 6) Any helpful tips or variations."
            
            return self.get_response(prompt)
        except Exception as e:
            # Provide specific recipe suggestions based on ingredients
            if ingredients:
                ingredient_str = ', '.join(ingredients).lower()
                if 'egg' in ingredient_str:
                    return """🥚 **Perfect Scrambled Eggs with Toast**

**Ingredients:**
• 2 large eggs
• 1 tbsp butter
• 2 slices whole grain bread
• Salt and pepper to taste
• Optional: 1/4 cup shredded cheese, fresh herbs

**Instructions:**
1. Crack eggs into a bowl and whisk with salt and pepper
2. Heat butter in a non-stick pan over medium-low heat
3. Pour in eggs and gently stir with a spatula until just set (2-3 minutes)
4. Add cheese if desired and fold gently
5. Toast bread and serve eggs on top
6. Garnish with fresh herbs if available

**Cooking Time:** 5 minutes
**Difficulty:** Easy
**Serves:** 1 person

**Tips:**
• Use medium-low heat for creamy, not rubbery eggs
• Don't over-stir - let the eggs form soft curds
• Add a splash of milk for extra creaminess
• Serve immediately for best texture

This is a quick, nutritious breakfast that's perfect for busy mornings!"""
                
                elif 'chicken' in ingredient_str:
                    return """🍗 **Simple Grilled Chicken Breast**

**Ingredients:**
• 2 chicken breasts (6-8 oz each)
• 2 tbsp olive oil
• 1 tsp each: salt, pepper, garlic powder
• Optional: 1 lemon, fresh herbs (rosemary, thyme)

**Instructions:**
1. Season chicken with salt, pepper, and garlic powder
2. Heat grill or pan to medium-high heat
3. Add oil and place chicken breasts
4. Cook 6-8 minutes per side until internal temperature reaches 165°F
5. Let rest 5 minutes before slicing
6. Squeeze lemon over top if desired

**Cooking Time:** 20 minutes
**Difficulty:** Easy
**Serves:** 2 people

**Tips:**
• Use a meat thermometer for perfect doneness
• Let chicken rest to retain juices
• Slice against the grain for tender pieces
• Great for salads, sandwiches, or meal prep

Perfect protein for any meal - healthy and versatile!"""
                
                else:
                    return f"""🍳 **Recipe Ideas for {', '.join(ingredients)}**

Here are some creative ways to use your ingredients:

**Quick Meal Options:**
1. **Stir-Fry**: Combine with vegetables and soy sauce
2. **Pasta Dish**: Toss with olive oil, garlic, and herbs
3. **Fresh Salad**: Mix with greens and a simple dressing
4. **Omelette**: If you have eggs, create a hearty breakfast

**Cooking Tips:**
• Start with simple recipes and build confidence
• Use herbs and spices to add flavor without calories
• Don't be afraid to experiment with combinations
• Cook in batches for easy meal prep

**Need More Specific Ideas?**
Tell me about your cooking experience level and any dietary preferences, and I'll suggest the perfect recipe for you!

**Want to try something new?** I can suggest recipes based on your favorite cuisines or cooking methods."""
            else:
                return self.get_fallback_response("recipe")

    def get_order_assistance(self, order_related_question: str) -> str:
        """
        Get assistance with order-related questions.
        """
        try:
            prompt = f"Order assistance question: {order_related_question}. Please provide helpful, specific guidance for this grocery order related question. Include practical steps and contact information if needed."
            return self.get_response(prompt)
        except Exception as e:
            return self.get_fallback_response("order")

    def get_grocery_tips(self, topic: str = None) -> str:
        """
        Get grocery shopping and meal planning tips.
        """
        try:
            if topic:
                prompt = f"Please provide helpful, practical tips about {topic} related to grocery shopping, meal planning, food storage, or healthy eating. Organize the response with clear categories and actionable advice."
            else:
                prompt = "Please provide comprehensive grocery shopping and meal planning tips. Include planning strategies, shopping tips, storage advice, and budget-friendly suggestions."
            
            return self.get_response(prompt)
        except Exception as e:
            return self.get_fallback_response("tip") 