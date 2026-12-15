from fastapi import FastAPI
import app.core.registery
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="API de gestion logistique YouExpress",
    version="1.0.0"
)
@app.get("/health",tags=["Health"])
def health()-> dict[str,str]:
    return {"status": "OK"}