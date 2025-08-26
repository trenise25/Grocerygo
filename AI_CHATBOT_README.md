# 🤖 GroceryGo AI Assistant

A free LLM-powered chatbot for the GroceryGo project that provides order assistance and food recipe recommendations using the Gemini API.

## Features

### 🛒 Order Assistance
- Help with order tracking and status
- Product recommendations
- Delivery information
- Payment assistance
- Customer support queries

### 🍳 Recipe Recommendations
- Personalized recipe suggestions based on available ingredients
- Dietary preference filtering (vegetarian, vegan, gluten-free, etc.)
- Cuisine type selection (Italian, Mexican, Asian, etc.)
- Complete ingredient lists with quantities
- Step-by-step cooking instructions
- Cooking time and difficulty level
- Nutritional tips

### 🛍️ Grocery Tips
- Meal planning advice
- Shopping tips and strategies
- Food storage recommendations
- Healthy eating guidance
- Budget-friendly shopping tips

## Installation & Setup

### 1. Install Dependencies
```bash
pip install google-generativeai==0.8.3
```

### 2. Database Migration
```bash
python manage.py makemigrations ai
python manage.py migrate
```

### 3. API Key Configuration
The chatbot is already configured with the provided Gemini API key:
```
AIzaSyAtpd2SaTUn7GuNDIqDXRLmeCQXfj3J-aA
```

## Usage

### Accessing the Chatbot
1. Navigate to your GroceryGo website
2. Click the "🤖 AI Assistant" button in the navigation bar
3. Start chatting with the AI assistant

### Quick Actions
The chatbot interface includes quick action buttons for common queries:
- **Order Help**: Get assistance with your orders
- **Dinner Recipe**: Get healthy dinner suggestions
- **Shopping Tips**: Learn grocery shopping strategies
- **Meal Planning**: Get help planning meals for the week
- **Healthy Snacks**: Discover nutritious snack ideas
- **Food Storage**: Learn how to store fresh vegetables

### Recipe Suggestions
Use the recipe form to get personalized recipe recommendations:
1. Enter available ingredients (optional)
2. Select dietary preferences (optional)
3. Choose cuisine type (optional)
4. Click "Get Recipe Suggestion"

### Chat History
- Authenticated users can view their chat history
- Access via the user dropdown menu → "Chat History"
- View previous conversations and responses

## API Endpoints

### Chat API
- **URL**: `/ai/chat/api/`
- **Method**: POST
- **Body**: `{"message": "user message", "session_id": "optional_session_id"}`

### Recipe Suggestion API
- **URL**: `/ai/recipe-suggestion/`
- **Method**: POST
- **Body**: `{"ingredients": ["chicken", "rice"], "dietary_preferences": "vegetarian", "cuisine_type": "Italian"}`

### Order Assistance API
- **URL**: `/ai/order-assistance/`
- **Method**: POST
- **Body**: `{"question": "How do I track my order?"}`

### Grocery Tips API
- **URL**: `/ai/grocery-tips/`
- **Method**: POST
- **Body**: `{"topic": "meal planning"}`

## File Structure

```
ai/
├── __init__.py
├── admin.py              # Admin interface for chat sessions
├── apps.py
├── models.py             # ChatSession and ChatMessage models
├── views.py              # Chatbot views and API endpoints
├── urls.py               # URL routing for chatbot
├── chatbot_service.py    # Core chatbot logic with Gemini API
├── migrations/           # Database migrations
└── test_chatbot.py      # Test script for chatbot functionality

templates/ai/
├── chat.html             # Main chat interface
├── chat_history.html     # Chat history view
└── chat_session_detail.html  # Individual chat session view
```

## Testing

Run the test script to verify chatbot functionality:
```bash
python ai/test_chatbot.py
```

## Features in Detail

### Smart Conversation Context
- Maintains conversation history for context-aware responses
- Limits history to last 10 messages for performance
- Session-based chat management

### Recipe Intelligence
- Analyzes available ingredients
- Considers dietary restrictions
- Suggests appropriate cooking methods
- Provides nutritional information

### Order Support
- Helps with order tracking
- Explains delivery processes
- Assists with payment issues
- Provides product recommendations

### User Experience
- Modern, responsive chat interface
- Real-time typing indicators
- Quick action buttons for common queries
- Mobile-friendly design
- Chat history for authenticated users

## Security & Privacy

- CSRF protection on all API endpoints
- Session-based chat management
- User authentication for chat history
- No sensitive data stored in chat messages

## Customization

### Modifying the System Prompt
Edit the `system_prompt` in `ai/chatbot_service.py` to customize the chatbot's personality and capabilities.

### Adding New Features
1. Add new methods to the `GroceryChatbot` class
2. Create corresponding API endpoints in `views.py`
3. Update the frontend interface in `templates/ai/chat.html`

### Styling
The chatbot uses custom CSS for a modern, gradient-based design. Modify the styles in `templates/ai/chat.html` to match your brand.

## Troubleshooting

### Common Issues

1. **API Key Errors**: Ensure the Gemini API key is valid and has sufficient quota
2. **Database Errors**: Run migrations to create required tables
3. **Import Errors**: Install the `google-generativeai` package
4. **CSRF Errors**: Ensure CSRF tokens are included in API requests

### Debug Mode
Enable Django debug mode to see detailed error messages:
```python
DEBUG = True  # in settings.py
```

## Support

For issues or questions about the AI chatbot:
1. Check the Django logs for error messages
2. Verify the Gemini API key is working
3. Test the chatbot using the provided test script
4. Check database migrations are applied correctly

---

**Note**: This chatbot is completely free to use with the provided Gemini API key. The API has usage limits, so monitor usage for production deployments. 