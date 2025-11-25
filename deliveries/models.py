# deliveries/models.py
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Delivery(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('on_the_way', 'En cours de livraison'),
        ('delivered', 'Livrée'),
    ]

    order_id = models.CharField(max_length=100, unique=True)
    customer_name = models.CharField(max_length=100)
    address = models.TextField()
    qr_code = models.CharField(max_length=255, unique=True)  # token unique
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivery_person = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Commande {self.order_id} - {self.status}"
