# =============================================================================
# Fichier: auth.py
# Projet: Rivesli - Application de révision en français
# Description: Routes API pour l'authentification et gestion des comptes utilisateurs.
# =============================================================================
from fastapi import APIRouter, Depends, status

from ...schemas.auth import (
    AuthOut,
    LoginOut,
    LoginRequest,
    RegisterRequest,
    UserOut,
)
from ..deps import AuthServiceDep, CurrentUserDep, get_optional_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/guest", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
async def create_guest(service: AuthServiceDep):
    user, token = await service.create_guest()
    return {"user": user, "token": token}


@router.post("/register", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    service: AuthServiceDep,
    header_token: str | None = Depends(get_optional_token),
):
    user, token = await service.register(
        body.email, body.password, body.guest_token or header_token
    )
    return {"user": user, "token": token}


@router.post("/login", response_model=LoginOut)
async def login(
    body: LoginRequest,
    service: AuthServiceDep,
    header_token: str | None = Depends(get_optional_token),
):
    user, token, merged = await service.login(
        body.email, body.password, body.guest_token or header_token
    )
    return {"user": user, "token": token, "merged": merged}


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUserDep):
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(user: CurrentUserDep, service: AuthServiceDep):
    await service.delete_account(user["id"])
