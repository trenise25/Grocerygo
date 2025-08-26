from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
import json
import uuid
import logging
import re
from decimal import Decimal
from .models import ChatSession, ChatMessage
from store.models import Product

# Set up logging
logger = logging.getLogger(__name__)

# No external LLM: all endpoints use local logic

def chat_view(request):
    """Main chat interface view"""
    return render(request, 'ai/chat.html')

@csrf_exempt
def chat_api(request):
    """API endpoint for chat interactions"""
    logger.info(f"Chat API called - Method: {request.method}")
    
    if request.method == 'POST':
        try:
            # Parse request data
            data = json.loads(request.body)
            message = data.get('message', '').strip()
            session_id = data.get('session_id', '')
            
            logger.info(f"Message: {message[:100]}..., Session ID: {session_id}")
            
            # Validate input
            if not message:
                return JsonResponse({
                    'error': 'Message cannot be empty',
                    'response': 'Please provide a message to continue our conversation.'
                }, status=400)
            
            # Get or create chat session
            if session_id:
                try:
                    session = ChatSession.objects.get(session_id=session_id)
                except ChatSession.DoesNotExist:
                    session_id = str(uuid.uuid4())
                    session = ChatSession.objects.create(
                        session_id=session_id,
                        user=request.user if request.user.is_authenticated else None
                    )
            else:
                session_id = str(uuid.uuid4())
                session = ChatSession.objects.create(
                    session_id=session_id,
                    user=request.user if request.user.is_authenticated else None
                )
            
            # Save user message
            ChatMessage.objects.create(
                session=session,
                message_type='user',
                content=message
            )
            
            # Get chat history (limit to last 20 messages for performance)
            chat_history = []
            previous_messages = ChatMessage.objects.filter(session=session).order_by('timestamp')
            # Get all messages except the current one, then take the last 20
            all_messages = list(previous_messages)
            if len(all_messages) > 1:  # If there are previous messages
                previous_messages_list = all_messages[:-1]  # Exclude current message
                # Take last 20 messages
                for msg in previous_messages_list[-20:]:
                    chat_history.append({
                        'type': msg.message_type,
                        'content': msg.content
                    })
            
            # Local responder (product-focused)
            logger.info("Getting local product Q&A response...")
            response = answer_product_question(message)
            logger.info(f"Local response: {response[:100]}...")
            
            # Save assistant response
            ChatMessage.objects.create(
                session=session,
                message_type='assistant',
                content=response
            )
            
            result = {
                'response': response,
                'session_id': session_id,
                'status': 'success'
            }
            logger.info(f"Returning successful response for session: {session_id}")
            return JsonResponse(result)
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            return JsonResponse({
                'error': 'Invalid JSON format',
                'response': 'There was an error processing your request. Please try again.'
            }, status=400)
            
        except Exception as e:
            logger.error(f"Chat API error: {str(e)}")
            import traceback
            return JsonResponse({
                'error': 'Internal server error',
                'response': 'I apologize, but I encountered an error. Please try again in a moment.',
                'debug': str(e),
                'trace': traceback.format_exc()
            }, status=500)
    
    return JsonResponse({
        'error': 'Invalid request method',
        'response': 'Please use POST method to send messages.'
    }, status=405)

@csrf_exempt
def recipe_suggestion_api(request):
    """API endpoint for recipe suggestions"""
    logger.info(f"Recipe API called - Method: {request.method}")
    
    if request.method == 'POST':
        try:
            # Parse request data
            data = json.loads(request.body)
            ingredients = data.get('ingredients', [])
            dietary_preferences = data.get('dietary_preferences', '').strip()
            cuisine_type = data.get('cuisine_type', '').strip()
            
            logger.info(f"Recipe API - Ingredients: {ingredients}, Dietary: {dietary_preferences}, Cuisine: {cuisine_type}")
            
            # Validate ingredients
            if isinstance(ingredients, str):
                ingredients = [ingredient.strip() for ingredient in ingredients.split(',') if ingredient.strip()]
            elif not isinstance(ingredients, list):
                ingredients = []
            
            # Simple local recipe suggestion (no external API)
            logger.info("Generating local recipe suggestion...")
            name = "Quick Pantry Bowl"
            if ingredients:
                name = f"Recipe using: {', '.join(ingredients[:3])}"
            parts = []
            parts.append(f"🍽️ {name}")
            if ingredients:
                parts.append("\nIngredients (approximate):")
                for i in ingredients[:10]:
                    parts.append(f"• {i}")
            if dietary_preferences:
                parts.append(f"\nDietary: {dietary_preferences}")
            if cuisine_type:
                parts.append(f"\nCuisine: {cuisine_type}")
            parts.append("\nSteps:\n1) Chop/prep ingredients\n2) Sauté base aromatics\n3) Add main ingredients and season\n4) Simmer until done\n5) Taste and adjust")
            parts.append("\nTime: ~20-30 min | Difficulty: Easy | Serves: 2")
            response = "\n".join(parts)
            logger.info(f"Recipe API - Response: {response[:100]}...")
            
            result = {
                'response': response,
                'status': 'success'
            }
            logger.info("Recipe API - Returning successful response")
            return JsonResponse(result)
            
        except json.JSONDecodeError as e:
            logger.error(f"Recipe API - JSON decode error: {str(e)}")
            return JsonResponse({
                'error': 'Invalid JSON format',
                'response': 'There was an error processing your recipe request. Please try again.'
            }, status=400)
            
        except Exception as e:
            logger.error(f"Recipe API - Error: {str(e)}")
            return JsonResponse({
                'error': 'Internal server error',
                'response': 'I apologize, but I encountered an error while generating recipe suggestions. Please try again.'
            }, status=500)
    
    return JsonResponse({
        'error': 'Invalid request method',
        'response': 'Please use POST method for recipe suggestions.'
    }, status=405)

@csrf_exempt
def order_assistance_api(request):
    """API endpoint for order assistance"""
    logger.info(f"Order assistance API called - Method: {request.method}")
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            question = data.get('question', '').strip()
            
            logger.info(f"Order assistance question: {question[:100]}...")
            
            # Validate input
            if not question:
                return JsonResponse({
                    'error': 'Question cannot be empty',
                    'response': 'Please provide a question about your order so I can help you.'
                }, status=400)
            
            # Local order assistance tips
            logger.info("Generating local order assistance...")
            response = (
                "📦 Order & Delivery Help\n\n"
                "• Track orders in your account dashboard.\n"
                "• Modify orders up to 1 hour before delivery.\n"
                "• Standard delivery: 2–4 hours; Express: 1–2 hours.\n"
                "• For issues, contact support via Help Center.\n\n"
                f"Your question: {question}"
            )
            logger.info(f"Order assistance response: {response[:100]}...")
            
            result = {
                'response': response,
                'status': 'success'
            }
            return JsonResponse(result)
            
        except json.JSONDecodeError as e:
            logger.error(f"Order assistance API - JSON decode error: {str(e)}")
            return JsonResponse({
                'error': 'Invalid JSON format',
                'response': 'There was an error processing your order question. Please try again.'
            }, status=400)
            
        except Exception as e:
            logger.error(f"Order assistance API - Error: {str(e)}")
            return JsonResponse({
                'error': 'Internal server error',
                'response': 'I apologize, but I encountered an error while processing your order question. Please try again.'
            }, status=500)
    
    return JsonResponse({
        'error': 'Invalid request method',
        'response': 'Please use POST method for order assistance.'
    }, status=405)

@csrf_exempt
def grocery_tips_api(request):
    """API endpoint for grocery tips"""
    logger.info(f"Grocery tips API called - Method: {request.method}")
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            topic = data.get('topic', '').strip()
            
            logger.info(f"Grocery tips topic: {topic}")
            
            # Local grocery tips
            logger.info("Generating local grocery tips...")
            if topic:
                response = (
                    f"🛒 Tips for {topic}:\n"
                    "• Plan meals and make a list.\n"
                    "• Check pantry first to avoid duplicates.\n"
                    "• Buy seasonal produce and compare unit prices.\n"
                    "• Store items properly to extend freshness."
                )
            else:
                response = (
                    "🛒 Grocery Tips:\n"
                    "• Shop perimeter first (fresh items).\n"
                    "• Use store brands for savings.\n"
                    "• Batch cook and portion for the week.\n"
                    "• Keep herbs in water and greens wrapped to stay fresh."
                )
            logger.info(f"Grocery tips response: {response[:100]}...")
            
            result = {
                'response': response,
                'status': 'success'
            }
            return JsonResponse(result)
            
        except json.JSONDecodeError as e:
            logger.error(f"Grocery tips API - JSON decode error: {str(e)}")
            return JsonResponse({
                'error': 'Invalid JSON format',
                'response': 'There was an error processing your grocery tips request. Please try again.'
            }, status=400)
            
        except Exception as e:
            logger.error(f"Grocery tips API - Error: {str(e)}")
            return JsonResponse({
                'error': 'Internal server error',
                'response': 'I apologize, but I encountered an error while generating grocery tips. Please try again.'
            }, status=500)
    
    return JsonResponse({
        'error': 'Invalid request method',
        'response': 'Please use POST method for grocery tips.'
    }, status=405)

@login_required
def chat_history(request):
    """View for displaying chat history"""
    try:
        sessions = ChatSession.objects.filter(user=request.user).order_by('-updated_at')
        logger.info(f"Retrieved {sessions.count()} chat sessions for user {request.user.id}")
        return render(request, 'ai/chat_history.html', {'sessions': sessions})
    except Exception as e:
        logger.error(f"Error retrieving chat history for user {request.user.id}: {str(e)}")
        return render(request, 'ai/chat_history.html', {'sessions': [], 'error': 'Unable to load chat history'})

def chat_session_detail(request, session_id):
    """View for displaying a specific chat session"""
    try:
        session = ChatSession.objects.get(session_id=session_id)
        messages = session.messages.all().order_by('timestamp')
        logger.info(f"Retrieved chat session {session_id} with {messages.count()} messages")
        return render(request, 'ai/chat_session_detail.html', {
            'session': session,
            'messages': messages
        })
    except ChatSession.DoesNotExist:
        logger.warning(f"Chat session {session_id} not found")
        return JsonResponse({
            'error': 'Session not found',
            'response': 'The requested chat session could not be found.'
        }, status=404)
    except Exception as e:
        logger.error(f"Error retrieving chat session {session_id}: {str(e)}")
        return JsonResponse({
            'error': 'Internal server error',
            'response': 'There was an error loading the chat session.'
        }, status=500)

# --- Local Product Q&A Chat API (no external LLM) ---
@csrf_exempt
@login_required
def gpt_chat_api(request):
    """Answer product-related questions using local DB data (Products, Category, Brand)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method', 'reply': 'Please use POST.'}, status=405)
    try:
        data = json.loads(request.body)
        message = (data.get('message') or '').strip()
        search_type = (data.get('search_type') or 'auto').strip().lower()
        if not message:
            return JsonResponse({'error': 'Message cannot be empty', 'reply': 'Please enter a message.'}, status=400)

        reply = answer_product_question(message, search_type=search_type)
        return JsonResponse({'reply': reply})
    except Exception as e:
        return JsonResponse({'error': str(e), 'reply': 'Sorry, something went wrong.'}, status=500)

def answer_product_question(message: str, search_type: str = 'auto') -> str:
    """Lightweight retrieval over Product to answer simple Q&A without external APIs.

    Handles:
    - Price lookups (e.g., "price of organic milk", "under 200")
    - Availability/stock (e.g., "do you have eggs in stock")
    - Basic search/listing (e.g., "show chocolates under 5")
    - Simple comparisons ("compare coke vs pepsi")
    """
    text = message.lower()
    search_type = (search_type or 'auto').lower()

    # simple typo corrections
    corrections = {
        'prize': 'price',
        'prise': 'price',
        'prce': 'price',
        'milkk': 'milk',
        'mlik': 'milk',
        'eggses': 'eggs',
    }
    for wrong, right in corrections.items():
        text = re.sub(rf"\b{re.escape(wrong)}\b", right, text)

    # stopwords and tokens
    stop = {
        'the','a','an','is','are','do','does','have','has','of','for','to','in','on','at','with','and','or','please','show','me','any','some','about','tell','find','list','get','i','we','you','your','how','much','what','whats','which','price','cost'
    }
    base_tokens = [t for t in re.findall(r"[a-z0-9]+", text) if t not in stop and len(t) > 1]

    # synonym expansion (simple, intent-oriented)
    synonyms = {
        'soda': ['soda', 'soft', 'drink', 'cola', 'pop', 'fizzy'],
        'chips': ['chips', 'crisps', 'snack', 'snacks'],
        'biscuits': ['biscuit', 'biscuits', 'cookie', 'cookies'],
        'milk': ['milk'],
        'cheese': ['cheese', 'cheeses'],
        'bread': ['bread', 'loaf'],
        'rice': ['rice', 'basmati'],
        'egg': ['egg', 'eggs'],
        'chocolate': ['chocolate', 'choco']
    }
    extra_terms = set()
    for _, words in synonyms.items():
        if any(w in text for w in words):
            extra_terms.update(words)

    # unit-aware terms (matches product titles like "1kg", "500 g", "2l", etc.)
    for qty, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(kg|g|gram|grams|l|liter|litre|ml|pack|pcs|pc)", text):
        combo1 = f"{qty}{unit}"
        combo2 = f"{qty} {unit}"
        extra_terms.update({combo1, combo2, unit})

    syn_terms = set(t for t in extra_terms if t not in base_tokens)
    tokens = list(dict.fromkeys(base_tokens + list(syn_terms)))

    # intents
    intent_price = any(k in text for k in ['price', 'cost', 'how much'])
    intent_stock = any(k in text for k in ['stock', 'available', 'availability', 'in stock', 'out of stock'])
    intent_compare = (' compare ' in f' {text} ') or (' vs ' in f' {text} ') or (' versus ' in f' {text} ')

    # bias by explicit search_type
    if search_type == 'price':
        intent_price = True
    elif search_type == 'stock':
        intent_stock = True
    elif search_type == 'compare':
        intent_compare = True

    # numeric budget detection
    num_match = re.search(r"(under|below|less than|<=|up to|over|above|more than|>=)?\s*[₹$]?\s*(\d+(?:\.\d+)?)", text)
    bound = None
    bound_type = None  # 'max' or 'min'
    if num_match:
        phrase = (num_match.group(1) or '').strip()
        value = Decimal(num_match.group(2))
        if phrase in ['under', 'below', 'less than', '<=', 'up to']:
            bound_type, bound = 'max', value
        elif phrase in ['over', 'above', 'more than', '>=']:
            bound_type, bound = 'min', value

    # comparison flow
    if intent_compare:
        lhs, rhs = None, None
        if ' vs ' in text:
            parts = text.split(' vs ', 1)
            lhs, rhs = parts[0], parts[1]
        elif ' versus ' in text:
            parts = text.split(' versus ', 1)
            lhs, rhs = parts[0], parts[1]
        elif 'compare' in text:
            rhs = text.split('compare', 1)[1]
            lhs = text.split('compare', 1)[0]

        def pick_one(fragment: str):
            subtokens = [t for t in re.findall(r"[a-z0-9]+", fragment) if t not in stop and len(t) > 1]
            q = Q()
            for t in subtokens:
                q |= Q(name__icontains=t) | Q(description__icontains=t) | Q(brand__name__icontains=t)
            return Product.objects.filter(q).order_by('name').first() if q else None

        p1 = pick_one(lhs or '')
        p2 = pick_one(rhs or '')
        if p1 and p2:
            return (
                f"Comparison:\n"
                f"• {p1.name} — ${p1.price} | Stock: {p1.stock} | {'Available' if p1.is_available else 'Unavailable'}\n"
                f"• {p2.name} — ${p2.price} | Stock: {p2.stock} | {'Available' if p2.is_available else 'Unavailable'}\n"
                f"Tip: Add either item to cart from its product page."
            )
        # fall back to listing

    # build general query
    q = Q()
    for t in tokens:
        q |= Q(name__icontains=t) | Q(description__icontains=t) | Q(category__name__icontains=t) | Q(brand__name__icontains=t)

    qs = Product.objects.all()
    if q:
        qs = qs.filter(q)
    if bound_type == 'max' and bound is not None:
        qs = qs.filter(price__lte=bound)
    if bound_type == 'min' and bound is not None:
        qs = qs.filter(price__gte=bound)

    # fetch candidates and score for relevance
    candidates = list(qs.select_related('category', 'brand')[:50])

    def score_product(p):
        name = (p.name or '').lower()
        brand = (getattr(p.brand, 'name', '') or '').lower()
        category = (getattr(p.category, 'name', '') or '').lower()
        desc = (p.description or '').lower()
        score = 0
        # core tokens have higher weight
        for t in base_tokens:
            if not t:
                continue
            if t in name:
                score += 10
            if t and brand and t in brand:
                score += 6
            if t and category and t in category:
                score += 6
            if t in desc:
                score += 2
        # synonym terms have lower weight
        for t in syn_terms:
            if not t:
                continue
            if t in name:
                score += 4
            if t and brand and t in brand:
                score += 2
            if t and category and t in category:
                score += 2
            if t in desc:
                score += 1
        # explicit search type boosts
        if search_type == 'category' and category and any(t in category for t in base_tokens):
            score += 4
        if search_type == 'price':
            score += 1
        if search_type == 'stock':
            score += 1
        return score

    scored = [(score_product(p), p) for p in candidates]
    scored = [sp for sp in scored if sp[0] > 0]
    if not scored:
        return (
            "I couldn't find matching products. Try being more specific (e.g., brand or category) or adjust the terms."
        )

    # sort by relevance, and price for budget/under bound
    if search_type == 'budget' or bound_type == 'max':
        scored.sort(key=lambda sp: ( -sp[0], sp[1].price ))
    else:
        scored.sort(key=lambda sp: ( -sp[0], sp[1].name.lower() ))

    # For precise queries (price/stock), prefer candidates whose NAME includes base tokens
    if intent_price or intent_stock:
        name_pref = []
        for sc, prod in scored:
            nm = (prod.name or '').lower()
            if any(t in nm for t in base_tokens):
                name_pref.append((sc, prod))
        if name_pref:
            scored = name_pref

    # single product detail mode uses the top-scored product
    if len(scored) == 1 or intent_price or intent_stock:
        p = scored[0][1]
        details = [
            f"<strong>{p.name}</strong>",
            f"Price: ${p.price}",
            f"Stock: {p.stock} ({'Available' if p.is_available else 'Unavailable'})",
        ]
        if p.brand:
            details.append(f"Brand: {p.brand.name}")
        if p.category:
            details.append(f"Category: {p.category.name}")
        try:
            url = p.get_url()
            details.append(f"<a href=\"{url}\">View product</a>")
        except Exception:
            pass
        return "\n".join(details)

    # list results
    lines = ["Top matches:"]
    for _, p in scored[:10]:
        status = 'Available' if p.is_available and p.stock > 0 else 'Out of stock'
        try:
            url = p.get_url()
            lines.append(f"• <a href=\"{url}\">{p.name}</a> — ${p.price} • {status}")
        except Exception:
            lines.append(f"• {p.name} — ${p.price} • {status}")
    if bound_type == 'max':
        lines.append(f"Filtered by price ≤ ${bound}")
    if bound_type == 'min':
        lines.append(f"Filtered by price ≥ ${bound}")
    return "\n".join(lines)