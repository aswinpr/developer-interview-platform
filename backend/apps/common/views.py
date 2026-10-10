from datetime import datetime, timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from infrastructure.mongodb.client import check_database_connection

@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    try:
        check_database_connection()
        database_status = "connected"
    except Exception:
        database_status = "unavailable"
    status_code = 200 if database_status == "connected" else 503
    return Response({
        "status": "ok" if status_code == 200 else "degraded",
        "service": "developer-interview-api",
        "database": database_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }, status=status_code)
