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

 ## ADMIN DASHBOARD

 
<img width="1018" height="421" alt="image" src="https://github.com/user-attachments/assets/5d4c2b13-4c3b-44de-8b09-e8ecfbc40cf4" />
<img width="943" height="709" alt="image" src="https://github.com/user-attachments/assets/3e50ad5a-ef6e-41bd-8b63-3ac465e3927b" />
<img width="591" height="668" alt="image" src="https://github.com/user-attachments/assets/a696ee2b-04c4-41b7-8433-b799ce69c773" />
<img width="634" height="187" alt="image" src="https://github.com/user-attachments/assets/e7fdebe4-607f-4831-ad83-99b819bbc67b" />

Multiple address management 


 <img width="666" height="231" alt="image" src="https://github.com/user-attachments/assets/aa06e0ba-91d7-4e47-a2b0-204c5252ddf8" />

Stripe Integration


<img width="662" height="229" alt="image" src="https://github.com/user-attachments/assets/58241b95-e4f8-4958-9be5-a00bbe127712" />
<img width="711" height="216" alt="image" src="https://github.com/user-attachments/assets/e62cad83-9c88-46ba-bea4-f7b7a034fdb0" />

 Chatbot Integration

 
<img width="220" height="262" alt="image" src="https://github.com/user-attachments/assets/0dd15a29-3ce4-4acc-abcc-d92d54bda848" />

## VENDOR DASHBOARD


<img width="641" height="425" alt="image" src="https://github.com/user-attachments/assets/74f636aa-98e5-40a6-8190-0cc5162aba11" />

Multiple producs adding and deleting 


<img width="975" height="495" alt="image" src="https://github.com/user-attachments/assets/5b264ddf-5127-4e0b-97c3-6425fbdf22b8" />

Analytics and Brand Management


<img width="938" height="350" alt="image" src="https://github.com/user-attachments/assets/e2c06ab6-137e-4ea8-aadb-a54abbd925ea" />
<img width="1058" height="403" alt="image" src="https://github.com/user-attachments/assets/90c38152-1cb6-4f9c-9da9-70d6493180b1" />

## LOGISTCS DASHBOARD


<img width="849" height="423" alt="image" src="https://github.com/user-attachments/assets/74d0059e-930a-4af4-ba2f-d6a3d49775ab" />
<img width="1023" height="567" alt="image" src="https://github.com/user-attachments/assets/88556aed-97f1-454e-9c99-e4f3d5e93c0e" />
<img width="1037" height="741" alt="image" src="https://github.com/user-attachments/assets/71fc00d4-0045-40d1-905d-8aeb1035cf40" />
<img width="1079" height="250" alt="image" src="https://github.com/user-attachments/assets/21dcdbe3-9347-4a6e-a232-c2f00fc21dd5" />

## WAREHOUSE DASHBOARD


<img width="1084" height="524" alt="image" src="https://github.com/user-attachments/assets/abd5c977-7802-4f46-aafc-f3377cb85585" />
<img width="1077" height="587" alt="image" src="https://github.com/user-attachments/assets/f7dc62ea-dd00-45de-91ca-1d5f61814399" />
<img width="1056" height="524" alt="image" src="https://github.com/user-attachments/assets/3d79ddc0-b09b-4c13-bcbd-7f2c73ba0ed7" />

## ADMIN DASHBOARD


Order Management 


<img width="1060" height="486" alt="image" src="https://github.com/user-attachments/assets/8819ccd1-7e2e-46ec-b6d6-3380059b9b8c" />
<img width="1085" height="509" alt="image" src="https://github.com/user-attachments/assets/1b209f2b-76ea-4550-a534-b5eca15cabe1" />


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
