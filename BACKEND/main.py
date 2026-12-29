import asyncio
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.extraction import router as extraction_router
from app.routers.auth import router as auth_router
from app.models.database import init_db
from app.routers.documents import router as documents_router
from app.routers.entreprises import router as entreprises_router
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from app.api2.routes import router as api2_router, router_admin as api2_admin_router
from app.api2.cles import init_tables_cles
from app.services.conservation import EFFACEMENT_AUTOMATIQUE, boucle_purge

load_dotenv()

IS_PROD = os.getenv("ENVIRONMENT", "development").lower() == "production"

# En production, la documentation interactive est désactivée
app = FastAPI(
    title="CniScan API",
    description="Service d'extraction et d'analyse de pièces d'identité",
    version="1.0.0",
    docs_url=None if IS_PROD else "/docs",
    redoc_url=None if IS_PROD else "/redoc",
    openapi_url=None if IS_PROD else "/openapi.json",
)
init_db()
init_tables_cles()


@app.on_event("startup")
async def demarrer_purge():
    # Efface chaque jour les extractions plus anciennes que la durée choisie par la structure
    # (désactivé tant que EFFACEMENT_AUTOMATIQUE n'est pas à "true")
    if EFFACEMENT_AUTOMATIQUE:
        app.state.tache_purge = asyncio.create_task(boucle_purge())

# Origines autorisées : liste séparée par des virgules dans le .env
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


app.include_router(extraction_router)
app.include_router(documents_router)
app.include_router(auth_router)
app.include_router(entreprises_router)
app.include_router(api2_router)
app.include_router(api2_admin_router)


# --- Documentation publique de l'API 2, pour les solutions clientes ---
# Toujours disponible, même en production, et limitée à la route /api2/extract.
_openapi_api2 = None


@app.get("/api2/openapi.json", include_in_schema=False)
def openapi_api2():
    global _openapi_api2
    if _openapi_api2 is None:
        _openapi_api2 = get_openapi(
            title="CniScan - API 2 (extraction de pièces d'identité)",
            version="1.0.0",
            description=(
                "Envoyez le recto (et si possible le verso) d'une CNI, d'un passeport ou d'un titre de séjour, "
                "avec votre clé dans l'en-tête `X-API-Key`. CniScan renvoie les champs lus et ne conserve rien."
            ),
            routes=api2_router.routes,
        )
        # Le champ verso accepte aussi "" (envoyé quand aucun fichier n'est choisi) : son schéma
        # devient « fichier OU texte », et Swagger affiche alors une case de texte au lieu d'un
        # bouton « Choisir un fichier ». On le présente donc comme un simple fichier.
        for schema in _openapi_api2.get("components", {}).get("schemas", {}).values():
            verso = schema.get("properties", {}).get("verso")
            if verso is not None:
                schema["properties"]["verso"] = {
                    "type": "string",
                    "format": "binary",
                    "title": "Verso",
                    "description": verso.get("description", ""),
                }
    return _openapi_api2


@app.get("/api2/docs", include_in_schema=False)
def docs_api2():
    return get_swagger_ui_html(openapi_url="/api2/openapi.json", title="CniScan - API 2")

@app.get("/")
def root():
    return {"message": "VisioID API is running ✅"}


@app.get("/health")
def health():
    return {"status": "healthy", "version": "1.0.0"}