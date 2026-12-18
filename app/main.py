from fastapi import FastAPI
from app.core import registery
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.destinataires.router import router as destinataires_router
from app.livreurs.router import router as livreurs_router
from app.zones.router import router as zones_router
from app.clients.router import router as clients_router

settings = get_settings()
setup_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    description="API de gestion logistique YouExpress",
    version="1.0.0"
)

register_exception_handlers(app)
app.include_router(zones_router)
app.include_router(clients_router)
app.include_router(destinataires_router)
app.include_router(livreurs_router)

@app.get("/health",tags=["Health"])
def health()-> dict[str,str]:
    return {"status": "OK"}