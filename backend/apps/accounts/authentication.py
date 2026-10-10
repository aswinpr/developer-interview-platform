import os
from datetime import datetime, timedelta, timezone
import jwt
from bson import ObjectId
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .repository import users

JWT_SECRET = os.environ.get("JWT_SECRET_KEY") or os.environ.get("DJANGO_SECRET_KEY")
if not JWT_SECRET:
    raise RuntimeError("Set JWT_SECRET_KEY or DJANGO_SECRET_KEY in the environment.")
JWT_LIFETIME_MINUTES = int(os.environ.get("JWT_LIFETIME_MINUTES", "30"))

def create_access_token(user_id):
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_LIFETIME_MINUTES),
        "type": "access",
    }, JWT_SECRET, algorithm="HS256")



class MongoAuthenticatedUser(dict):
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False


class MongoJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")

        if not header:
            return None

        parts = header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed(
                "Use Authorization: Bearer <token>."
            )

        try:
            payload = jwt.decode(
                parts[1],
                JWT_SECRET,
                algorithms=["HS256"],
            )

            if payload.get("type") != "access":
                raise AuthenticationFailed("Invalid access token.")

            user_id = ObjectId(payload["sub"])

        except AuthenticationFailed:
            raise
        except Exception:
            raise AuthenticationFailed("Invalid or expired access token.")

        user = users.find_one({
            "_id": user_id,
            "is_active": True,
        })

        if not user:
            raise AuthenticationFailed("User not found or inactive.")

        authenticated_user = MongoAuthenticatedUser(user)

        print(
            "CUSTOM AUTH ACTIVE:",
            type(authenticated_user).__name__,
            "is_authenticated:",
            authenticated_user.is_authenticated,
        )

        return authenticated_user, None

    def authenticate_header(self, request):
        return "Bearer"
