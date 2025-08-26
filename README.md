                                                       # GroceryGo - E-commerce Platform

GroceryGo is a comprehensive e-commerce platform for grocery shopping, featuring user authentication, product management, shopping cart, order processing, and delivery tracking.

## 🛠️ Tech Stack

- **Backend**: Django 4.2.7
- **Frontend**: HTML, CSS, JavaScript, Bootstrap
- **Database**: SQLite (Development), PostgreSQL (Production-ready)
- **Authentication**: Django AllAuth
- **Payments**: Stripe Integration
- **Deployment**: Ready for Heroku/Railway/Docker

## ✨ Features

### User Features
- User registration and authentication
- Product browsing and search
- Shopping cart management
- Order tracking
- Wishlist
- Address management
- Order history

### Vendor Features
- Product management
- Inventory tracking
- Order management
- Sales analytics

### Delivery Features
- Delivery tracking
- Route optimization
- Delivery agent assignment
- Real-time status updates

### Admin Features
- User management
- Product catalog management
- Order management
- Dashboard with analytics

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- pip
- Virtual Environment (recommended)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/trenise25/Grocerygo.git
   cd grocerygo
   ```

2. Create and activate virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   - Copy `.env.example` to `.env`
   - Update the environment variables in `.env`

5. Run migrations:
   ```bash
   python manage.py migrate
   ```

6. Create superuser:
   ```bash
   python manage.py createsuperuser
   ```

7. Run the development server:
   ```bash
   python manage.py runserver
   ```

## 📸 Screenshots

<!-- Add your screenshots here -->
### Home Page
![Home Page](screenshots/home.png)

### Product Listing
![Products](screenshots/products.png)

### Shopping Cart
![Cart](screenshots/cart.png)

### Checkout
![Checkout](screenshots/checkout.png)

### Admin Dashboard
![Admin](screenshots/admin.png)

## 📂 Project Structure

```
grocerygo/
├── accounts/           # User authentication and profiles
├── agents/             # Delivery agent management
├── ai/                 # AI/ML features
├── cart/               # Shopping cart functionality
├── grocerygo/          # Main project settings
├── logistics/          # Delivery and logistics
├── orders/             # Order processing
├── payments/           # Payment processing
├── static/             # Static files (CSS, JS, images)
├── store/              # Core e-commerce functionality
├── templates/          # HTML templates
├── vendors/            # Vendor management
└── warehouse/          # Inventory management
```


## 👏 Support

Give a ⭐️ if this project helped you!
