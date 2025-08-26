from store.models import Product, Review

def add_dummy_reviews():
    dummy_data = [
        {"reviewer": "Alice", "rating": 5, "comment": "Great product! Highly recommended."},
        {"reviewer": "Bob", "rating": 4, "comment": "Pretty good, would buy again."},
        {"reviewer": "Charlie", "rating": 3, "comment": "It's okay, could be better."},
    ]
    for product in Product.objects.all():
        for data in dummy_data:
            Review.objects.get_or_create(product=product, reviewer=data["reviewer"], defaults={
                "rating": data["rating"],
                "comment": data["comment"]
            })
    print("Dummy reviews added for all products.")

if __name__ == "__main__":
    add_dummy_reviews()
