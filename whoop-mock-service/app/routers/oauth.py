"""OAuth endpoints for WHOOP Mock Service."""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from app.auth import (
    create_access_token,
    create_refresh_token,
    generate_authorization_code,
    get_authorization_code,
    store_authorization_code,
    verify_token,
)
from app.config import settings
from app.models import ErrorResponse, TokenResponse

router = APIRouter(prefix="/oauth", tags=["oauth"])


@router.get("/authorize")
async def authorize(
    response_type: str = Query(...),
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    scope: str = Query(...),
    state: str = Query(None),
):
    """
    OAuth authorization endpoint.

    In a real implementation, this would show a login page.
    For testing, we automatically approve and redirect with a code.
    """
    # Validate parameters
    if response_type != "code":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only 'code' response_type is supported",
        )

    if client_id != settings.mock_client_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid client_id"
        )

    # Generate authorization code
    code = generate_authorization_code()

    # Mock user_id (in real implementation, this would be the authenticated user)
    user_id = 12345

    # Store the authorization code
    store_authorization_code(code, user_id, scope, redirect_uri)

    # Build redirect URL
    redirect_url = f"{redirect_uri}?code={code}"
    if state:
        redirect_url += f"&state={state}"

    return RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)


@router.post("/token", response_model=TokenResponse)
async def token(
    grant_type: Annotated[str, Form()],
    client_id: Annotated[str, Form()],
    client_secret: Annotated[str, Form()],
    code: Annotated[str | None, Form()] = None,
    refresh_token: Annotated[str | None, Form()] = None,
    redirect_uri: Annotated[str | None, Form()] = None,
):
    """
    OAuth token endpoint.

    Supports both authorization_code and refresh_token grant types.
    """
    # Validate client credentials
    if (
        client_id != settings.mock_client_id
        or client_secret != settings.mock_client_secret
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorResponse(
                error="invalid_client", error_description="Invalid client credentials"
            ).model_dump(),
        )

    if grant_type == "authorization_code":
        if not code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error="invalid_request",
                    error_description="code is required for authorization_code grant",
                ).model_dump(),
            )

        # Retrieve authorization code
        auth_data = get_authorization_code(code)
        if not auth_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error="invalid_grant",
                    error_description="Invalid or expired authorization code",
                ).model_dump(),
            )

        # Validate redirect_uri matches
        if redirect_uri and redirect_uri != auth_data["redirect_uri"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error="invalid_grant",
                    error_description="redirect_uri does not match",
                ).model_dump(),
            )

        user_id = auth_data["user_id"]
        scope = auth_data["scope"]

    elif grant_type == "refresh_token":
        if not refresh_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error="invalid_request",
                    error_description="refresh_token is required for refresh_token grant",
                ).model_dump(),
            )

        try:
            payload = verify_token(refresh_token, token_type="refresh")
            user_id = int(payload["sub"])
            # Use default scope for refresh
            scope = "read:profile read:cycles read:recovery read:workout read:sleep read:body_measurement offline"
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=ErrorResponse(
                    error="invalid_grant",
                    error_description="Invalid or expired refresh token",
                ).model_dump(),
            )

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error="unsupported_grant_type",
                error_description=f"Grant type '{grant_type}' is not supported",
            ).model_dump(),
        )

    # Generate tokens
    access_token = create_access_token(user_id, scope)
    new_refresh_token = create_refresh_token(user_id)

    return TokenResponse(
        access_token=access_token,
        token_type="Bearer",
        expires_in=settings.access_token_expire_seconds,
        refresh_token=new_refresh_token,
        scope=scope,
        user_id=user_id,
    )
