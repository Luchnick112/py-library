import os

import stripe

from app import settings
from payments.models import Payments

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_checkout_session(borrowing, success_url, cancel_url):
    duration = borrowing.expected_return_date - borrowing.borrow_date
    days = max(duration.days, 1)
    total_price = borrowing.book.daily_fee * days

    session = stripe.checkout.Session.create(
        line_items=[
            {
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": borrowing.book.title,
                    },
                    "unit_amount": int(total_price * 100),
                },
                "quantity": 1,
            }
        ],
        payment_method_types=["card"],
        mode="payment",
        success_url=success_url,
        cancel_url=cancel_url,
    )

    payment = Payments.objects.create(
        status=Payments.Status.PENDING,
        type=Payments.Type.PAYMENT,
        borrowing=borrowing,
        session_url=session.url,
        session_id=session.id,
        money_to_pay=total_price,
    )

    return payment
