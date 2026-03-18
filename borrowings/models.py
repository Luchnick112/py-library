import datetime

from django.conf import settings
from django.db.models import F, Q, CheckConstraint
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.db import models

from book.models import Book


class Borrowing(models.Model):
    borrow_date = models.DateField(auto_now_add=True)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="borrowings")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="borrowings"
    )

    def __str__(self):
        return f"Borrowed {self.book.title} by {self.user.email} on {self.borrow_date}"

    def clean(self):
        borrow_date = self.borrow_date or timezone.now().date()
        if self.expected_return_date <= borrow_date:
            raise ValidationError(
                {
                    "expected_return_date": _(
                        "Expected return date must be after borrow date."
                    )
                }
            )
        if self.actual_return_date and self.actual_return_date < borrow_date:
            raise ValidationError(
                {
                    "actual_return_date": _(
                        "Actual return date must be after borrow date."
                    )
                }
            )
        if isinstance(self.actual_return_date, datetime.datetime):
            self.actual_return_date = self.actual_return_date.date()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    class Meta:
        constraints = [
            CheckConstraint(
                condition=Q(expected_return_date__gt=F("borrow_date")),
                name="expected_after_borrow_date",
            ),
            CheckConstraint(
                condition=Q(actual_return_date__isnull=True)
                | Q(actual_return_date__gte=F("borrow_date")),
                name="actual_after_borrow_date",
            ),
        ]
