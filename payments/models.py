from django.db import models

from borrowings.models import Borrowing


class Payments(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "pending"
        PAID = "PAID", "paid"

    class Type(models.TextChoices):
        PAYMENT = "PAYMENT", "payment"
        FINE = "FINE", "fine"

    status = models.CharField(
        max_length=7, choices=Status.choices, default=Status.PENDING
    )
    type = models.CharField(max_length=7, choices=Type.choices, default=Type.PAYMENT)
    borrowing = models.ForeignKey(
        Borrowing, on_delete=models.CASCADE, related_name="payments"
    )
    session_url = models.URLField(max_length=500)
    session_id = models.CharField(max_length=500, unique=True)
    money_to_pay = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"self.session_id - self.type - self.money_to_pay"
