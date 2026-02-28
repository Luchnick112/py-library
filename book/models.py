from django.core.validators import MinValueValidator
from django.db import models

class Book(models.Model):
    class Cover(models.TextChoices):
        SOFT = "SOFT", "soft cover"
        HARD = "HARD", "hard cover"

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    cover = models.CharField(
        max_length=5,
        choices=Cover.choices,
        default=Cover.SOFT
    )
    inventory = models.PositiveIntegerField()
    daily_fee = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    def __str__(self):
        return self.title
