# Py Library

Py Library is a Django REST API for managing books, borrowings, payments, and user accounts in a small library service.

## Features

- Custom user model with email-based authentication
- JWT auth endpoints for access and refresh tokens
- Book catalog with admin-only write access
- Borrowing flow with inventory control
- Stripe checkout session creation for borrowing payments and overdue fines
- Payment tracking with success and cancel endpoints
- Telegram notifications for new borrowings, returns, and overdue items
- Celery worker and Celery Beat support for background jobs
- OpenAPI schema with Swagger and Redoc

## Tech Stack

- Python 3.13
- Django 6
- Django REST Framework
- Simple JWT
- drf-spectacular
- PostgreSQL
- Celery
- Redis
- Stripe

## Project Structure

- `user` - custom user model, registration, JWT-based profile management
- `book` - book CRUD and permissions
- `borrowings` - borrowing creation, filtering, returns, fine calculation
- `payments` - Stripe checkout integration and payment status endpoints
- `services` - Telegram integration and Celery tasks
- `app` - project settings, URLs, Celery config

## API Endpoints

Base API path: `http://127.0.0.1:8000/api/`

- `users/` - create user
- `users/token/` - obtain JWT pair
- `users/token/refresh/` - refresh access token
- `users/token/verify/` - verify token
- `users/me/` - retrieve or update current user
- `book/` - books list and CRUD
- `borrowings/` - borrowings list and CRUD
- `borrowings/{id}/return/` - return a borrowed book
- `payments/` - payments list
- `payments/success/?session_id=...` - mark Stripe payment as paid
- `payments/cancel/` - payment cancel endpoint
- `doc/` - OpenAPI schema
- `doc/swagger/` - Swagger UI
- `doc/redoc/` - Redoc UI

## Custom Endpoints

### `POST /api/borrowings/`

Creates a borrowing for the authenticated user.

Request body:

```json
{
  "book": 1,
  "expected_return_date": "2026-03-25"
}
```

Behavior:

- validates book availability
- decreases book inventory by 1
- creates a borrowing record
- creates a Stripe checkout session for the payment

Response:

```json
{
  "borrowing": {
    "id": 1,
    "borrow_date": "2026-03-17",
    "expected_return_date": "2026-03-25",
    "actual_return_date": null,
    "book": {},
    "user": {},
    "payments": []
  },
  "checkout_url": "https://checkout.stripe.com/..."
}
```

### `POST /api/borrowings/{id}/return/`

Returns a borrowed book.

Behavior:

- marks `actual_return_date`
- increases book inventory by 1
- if the book is overdue, creates a fine payment session
- if there is no overdue fine, returns the updated borrowing

Possible response without fine:

```json
{
  "details": "Book returned successfully.",
  "data": {}
}
```

Possible response with fine:

```json
{
  "detail": "Book returned with fine",
  "fine_amount": 10.0,
  "checkout_url": "https://checkout.stripe.com/..."
}
```

### `GET /api/payments/success/?session_id=<stripe_session_id>`

Confirms a successful Stripe payment.

Parameters:

- `session_id` - required Stripe Checkout Session ID

Behavior:

- checks the Stripe session status
- marks the local payment as `PAID` when Stripe returns `paid`

### `GET /api/payments/cancel/`

Cancel redirect endpoint for Stripe checkout.

Behavior:

- returns a cancellation message
- does not update payment status

## Permissions and Behavior

- Unauthenticated users can create an account and obtain JWT tokens.
- Only authenticated users can work with borrowings and payments.
- Book write operations are restricted to admin users.
- Regular users can see only their own borrowings and payments.
- Staff users can see all borrowings and payments.
- Creating a borrowing decreases book inventory and creates a Stripe payment session.
- Returning a book increases inventory; overdue returns create a fine payment session.

## Filtering

Borrowings support query params:

- `is_active=true` - only active borrowings
- `is_active=false` - only returned borrowings
- `user_id=<id>` - filter by user for staff users

## Environment Variables

Create a `.env` file in the project root.

Required settings:

- `SECRET_KEY`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `STRIPE_SECRET_KEY`

Example:

```env
SECRET_KEY=your-secret-key
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
TELEGRAM_CHAT_ID=your-telegram-chat-id
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
STRIPE_SECRET_KEY=your-stripe-secret-key
POSTGRES_DB=library
POSTGRES_USER=library
POSTGRES_PASSWORD=library
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

## Local Setup

1. Create and activate a virtual environment.
2. Install dependencies.
3. Start PostgreSQL and create a database.
4. Create `.env`.
5. Update `app/settings.py` to use the PostgreSQL `DATABASES` block instead of SQLite.
6. Run migrations.
7. Start Django.

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

PostgreSQL example:

```sql
CREATE DATABASE library;
```

## Docker Setup

Run the full stack with Django, PostgreSQL, Redis, Celery worker, and Celery Beat:

```powershell
docker compose up --build
```

The app will be available at `http://127.0.0.1:8000/`.

## Running Tests

```powershell
.\.venv\Scripts\python.exe manage.py test
```

## Background Jobs

Celery services included in `docker-compose.yml`:

- `worker` - executes async tasks
- `beat` - schedules periodic tasks

Current tasks in `services.tasks`:

- `new_borrowing_notification`
- `overdue_borrowing_notification`
- `return_borrowing_notification`

## Notes

- `docker-compose.yml` is already prepared for PostgreSQL, Redis, Celery worker, and Celery Beat.
- In the current [`app/settings.py`](E:\MateAcademy\Django\PycharmProjects\py-library\app\settings.py) the PostgreSQL `DATABASES` block is still commented out, so switch it on before using Postgres locally or in Docker.
- `DEBUG` is enabled in the current settings and should be adjusted for production.
