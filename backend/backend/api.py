"""FastAPI app factory: solo monta routers y middleware.

Toda la lógica está en `services/`. Toda la I/O en `repositories/`. Este archivo
es deliberadamente delgado.
"""
from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import admin, chat, health

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="UdeC Planeación QA Backend",
        version="0.2.0",
        description=(
            "Backend de retrieval semántico entrenado con los documentos de "
            "Gestión de Planeación Institucional de la Universidad de Cundinamarca. "
            "Capas: routers → services → repositories. Solo responde con base "
            "en la data ingerida."
        ),
    )

    # CORS abierto: cualquier origen puede consumir el API.
    # `allow_credentials` debe ser False cuando se usa "*", por spec del navegador.
    allowed = os.environ.get("BACKEND_CORS_ORIGINS", "*")
    origins = [o.strip() for o in allowed.split(",") if o.strip()]
    wildcard = "*" in origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=not wildcard,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(admin.router)
    app.include_router(chat.router)
    return app


app = create_app()
