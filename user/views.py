from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication

from user.serializers import UserSerializer


@extend_schema(
    summary="Create user",
    description="Register a new user with email and password.",
    request=UserSerializer,
    responses={201: UserSerializer},
)
class CreateUserView(generics.CreateAPIView):
    serializer_class = UserSerializer


@extend_schema_view(
    get=extend_schema(
        summary="Get current user",
        description="Return the authenticated user profile.",
        responses={200: UserSerializer},
    ),
    patch=extend_schema(
        summary="Update current user",
        description="Partially update the authenticated user profile.",
        request=UserSerializer,
        responses={200: UserSerializer},
    ),
    put=extend_schema(
        summary="Replace current user",
        description="Fully update the authenticated user profile.",
        request=UserSerializer,
        responses={200: UserSerializer},
    ),
)
class ManageUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user
