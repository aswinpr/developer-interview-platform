from pymongo.errors import DuplicateKeyError
from django.contrib.auth.hashers import make_password, check_password
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .authentication import MongoJWTAuthentication, create_access_token
from .repository import create_user, find_user_by_email
from .serializers import RegisterSerializer, LoginSerializer

def safe_user(user):
    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "created_at": user["created_at"].isoformat() if user.get("created_at") else None,
    }

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if find_user_by_email(data["email"]):
        return Response({"email": ["An account with this email already exists."]}, status=status.HTTP_409_CONFLICT)
    try:
        user = create_user(data["name"], data["email"], make_password(data["password"]))
    except DuplicateKeyError:
        return Response({"email": ["An account with this email already exists."]}, status=status.HTTP_409_CONFLICT)
    return Response({
        "message": "Registration successful.",
        "user": safe_user(user),
        "access": create_access_token(user["_id"]),
    }, status=status.HTTP_201_CREATED)

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = find_user_by_email(data["email"])
    if not user or not check_password(data["password"], user.get("password_hash", "")) or not user.get("is_active"):
        return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)
    return Response({
        "message": "Login successful.",
        "user": safe_user(user),
        "access": create_access_token(user["_id"]),
    })

@api_view(["GET"])
@authentication_classes([MongoJWTAuthentication])
@permission_classes([IsAuthenticated])
def me(request):
    return Response({"user": safe_user(request.user)})
