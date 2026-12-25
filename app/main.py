from fastapi import FastAPI
from app.core import registery
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.auth.router import router as auth_router
from app.chatbot.router import router as chatbot_router
from app.colis.livreur_router import router as livreur_colis_router
from app.colis.public_router import router as public_colis_router
from app.colis.router import router as colis_router
from app.destinataires.router import router as destinataires_router
from app.historique.router import router as historique_router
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
app.include_router(auth_router)
app.include_router(zones_router)
app.include_router(clients_router)
app.include_router(destinataires_router)
app.include_router(livreurs_router)
app.include_router(colis_router)
app.include_router(livreur_colis_router)
app.include_router(public_colis_router)
app.include_router(historique_router)
app.include_router(chatbot_router)

@app.get("/health",tags=["Health"])
def health()-> dict[str,str]:
    return {"status": "OK"}