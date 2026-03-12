from os import path

urlpatterns = [
    path("success/", "success_view", name="success"),
    path("cancel/", "cancel_view", name="cancel"),
]
