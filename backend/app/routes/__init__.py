from .auth import router as auth_router
from .consulta import router as consulta_router
from .consulta_local import router as consulta_local_router
from .consulta_ia import router as consulta_ia_router
from .license import router as license_router
from .admin import router as admin_router

__all__ = [
    "auth_router", 
    "consulta_router", 
    "consulta_local_router", 
    "consulta_ia_router", 
    "license_router", 
    "admin_router"
]
