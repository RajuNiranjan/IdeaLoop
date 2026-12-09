"""Authentication endpoints exclusively for Google & Microsoft OAuth 2.0 / OIDC and custom JWT tokens."""

from urllib.parse import urlencode, urlsplit

from fastapi import APIRouter, Cookie, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import (
    SlidingWindowRateLimiter,
    get_client_ip,
    get_db,
    rate_limit,
    require_authenticated_user,
)
from app.core.exceptions import AppException, AuthenticationError
from app.models.user import User
from app.schemas.auth import (
    AuthUserResponse,
    LogoutRequest,
    OAuthLoginInitResponse,
    RefreshTokenRequest,
    TokenResponse,
)
from app.schemas.common import APIResponse
from app.services.admin_service import get_runtime_sso_settings
from app.services.auth_service import AuthService
from app.services.token_service import TokenService
from app.utils.enums import OAuthProvider

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "idealoop_refresh_token"
_auth_rate_limiter = SlidingWindowRateLimiter(max_requests=settings.RATE_LIMIT_AUTH_PER_MINUTE)


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN or None,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        domain=settings.COOKIE_DOMAIN or None,
        path="/api/v1/auth",
    )


def _get_safe_redirect_url(redirect_after: str | None) -> str | None:
    """Validate redirect_after against allowed origin (scheme + netloc), preventing open redirects."""
    if not redirect_after:
        return None
    candidate = redirect_after.strip()
    if candidate.startswith("/") and not candidate.startswith("//"):
        return f"{settings.FRONTEND_URL.rstrip('/')}{candidate}"

    parsed = urlsplit(candidate)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None

    allowed_origins = {
        (urlsplit(origin).scheme.lower(), urlsplit(origin).netloc.lower())
        for origin in {settings.FRONTEND_URL, *settings.cors_origins_list}
        if origin
    }
    if (parsed.scheme.lower(), parsed.netloc.lower()) in allowed_origins:
        return candidate
    return None


async def _handle_provider_callback(
    *,
    provider: OAuthProvider,
    provider_label: str,
    request: Request,
    response: Response,
    code: str | None,
    state: str | None,
    error: str | None,
    db: AsyncSession,
):
    if error:
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL.rstrip('/')}/login?{urlencode({'error': error})}",
            status_code=302,
        )
    if not code or not state:
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL.rstrip('/')}/login?{urlencode({'error': 'Missing OAuth authorization code or state'})}",
            status_code=302,
        )

    auth_service = AuthService(db)
    try:
        token_pair, redirect_after = await auth_service.handle_oauth_callback(
            provider=provider,
            code=code,
            state=state,
            user_agent=request.headers.get("User-Agent"),
            ip_address=get_client_ip(request),
        )
    except AppException as exc:
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL.rstrip('/')}/login?{urlencode({'error': exc.message})}",
            status_code=302,
        )

    safe_redirect = _get_safe_redirect_url(redirect_after)
    if safe_redirect:
        separator = "&" if "?" in safe_redirect else "?"
        redir = RedirectResponse(
            url=f"{safe_redirect}{separator}{urlencode({'session_id': str(token_pair.session_id)})}",
            status_code=302,
        )
        _set_refresh_cookie(redir, token_pair.refresh_token)
        return redir

    _set_refresh_cookie(response, token_pair.refresh_token)
    return APIResponse(
        message=f"{provider_label} authentication successful",
        data=TokenResponse(
            access_token=token_pair.access_token,
            refresh_token=token_pair.refresh_token,
            expires_in=token_pair.expires_in,
            session_id=token_pair.session_id,
            user=AuthUserResponse.model_validate(token_pair.user),
        ),
    )


@router.get(
    "/providers",
    response_model=APIResponse[dict],
    summary="List currently enabled SSO providers (public)",
)
async def list_sso_providers(
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    sso_cfg = await get_runtime_sso_settings(db)
    return APIResponse(
        message="SSO providers retrieved successfully",
        data=sso_cfg,
    )


@router.get(
    "/google/login",
    summary="Initiate Google OAuth 2.0 / OIDC login",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_google_login"))],
)
async def google_login(
    redirect: bool = Query(default=True, description="Redirect directly to Google if true, else return URL JSON"),
    redirect_after: str | None = Query(default=None, description="Optional frontend callback redirect path"),
    db: AsyncSession = Depends(get_db),
):
    auth_service = AuthService(db)
    auth_url = await auth_service.initiate_oauth_login(
        provider=OAuthProvider.GOOGLE,
        redirect_after=redirect_after,
    )
    if redirect:
        return RedirectResponse(url=auth_url, status_code=302)
    return APIResponse(
        message="Google authorization URL generated",
        data=OAuthLoginInitResponse(provider=OAuthProvider.GOOGLE, authorization_url=auth_url),
    )


@router.get(
    "/google/link",
    response_model=APIResponse[OAuthLoginInitResponse],
    summary="Initiate Google account linking for an authenticated user",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_google_link"))],
)
async def google_link(
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[OAuthLoginInitResponse]:
    auth_service = AuthService(db)
    auth_url = await auth_service.initiate_oauth_login(
        provider=OAuthProvider.GOOGLE,
        link_user_id=current_user.id,
    )
    return APIResponse(
        message="Google account linking URL generated",
        data=OAuthLoginInitResponse(provider=OAuthProvider.GOOGLE, authorization_url=auth_url),
    )


@router.get(
    "/google/callback",
    response_model=APIResponse[TokenResponse],
    summary="Handle Google OAuth 2.0 callback",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_google_callback"))],
)
async def google_callback(
    request: Request,
    response: Response,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    return await _handle_provider_callback(
        provider=OAuthProvider.GOOGLE,
        provider_label="Google",
        request=request,
        response=response,
        code=code,
        state=state,
        error=error,
        db=db,
    )


@router.get(
    "/microsoft/login",
    summary="Initiate Microsoft OAuth 2.0 / OIDC login",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_ms_login"))],
)
async def microsoft_login(
    redirect: bool = Query(default=True, description="Redirect directly to Microsoft if true, else return URL JSON"),
    redirect_after: str | None = Query(default=None, description="Optional frontend callback redirect path"),
    db: AsyncSession = Depends(get_db),
):
    auth_service = AuthService(db)
    auth_url = await auth_service.initiate_oauth_login(
        provider=OAuthProvider.MICROSOFT,
        redirect_after=redirect_after,
    )
    if redirect:
        return RedirectResponse(url=auth_url, status_code=302)
    return APIResponse(
        message="Microsoft authorization URL generated",
        data=OAuthLoginInitResponse(provider=OAuthProvider.MICROSOFT, authorization_url=auth_url),
    )


@router.get(
    "/microsoft/link",
    response_model=APIResponse[OAuthLoginInitResponse],
    summary="Initiate Microsoft account linking for an authenticated user",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_ms_link"))],
)
async def microsoft_link(
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[OAuthLoginInitResponse]:
    auth_service = AuthService(db)
    auth_url = await auth_service.initiate_oauth_login(
        provider=OAuthProvider.MICROSOFT,
        link_user_id=current_user.id,
    )
    return APIResponse(
        message="Microsoft account linking URL generated",
        data=OAuthLoginInitResponse(provider=OAuthProvider.MICROSOFT, authorization_url=auth_url),
    )


@router.get(
    "/microsoft/callback",
    response_model=APIResponse[TokenResponse],
    summary="Handle Microsoft OAuth 2.0 callback",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_ms_callback"))],
)
async def microsoft_callback(
    request: Request,
    response: Response,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    return await _handle_provider_callback(
        provider=OAuthProvider.MICROSOFT,
        provider_label="Microsoft",
        request=request,
        response=response,
        code=code,
        state=state,
        error=error,
        db=db,
    )


@router.post(
    "/refresh",
    response_model=APIResponse[TokenResponse],
    summary="Rotate refresh token and issue a new access/refresh token pair",
    dependencies=[Depends(rate_limit(_auth_rate_limiter, "auth_refresh"))],
)
async def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = None,
    cookie_refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[TokenResponse]:
    raw_token = (payload.refresh_token if payload and payload.refresh_token else None) or cookie_refresh_token
    if not raw_token:
        raise AuthenticationError("Refresh token is missing")

    token_service = TokenService(db)
    token_pair = await token_service.rotate_refresh_token(
        raw_refresh_token=raw_token,
        user_agent=request.headers.get("User-Agent"),
        ip_address=get_client_ip(request),
    )
    _set_refresh_cookie(response, token_pair.refresh_token)
    return APIResponse(
        message="Tokens refreshed successfully",
        data=TokenResponse(
            access_token=token_pair.access_token,
            refresh_token=token_pair.refresh_token,
            expires_in=token_pair.expires_in,
            session_id=token_pair.session_id,
            user=AuthUserResponse.model_validate(token_pair.user),
        ),
    )


@router.post(
    "/logout",
    response_model=APIResponse[dict],
    summary="Logout current session and revoke refresh token family",
)
async def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    cookie_refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    raw_token = (payload.refresh_token if payload and payload.refresh_token else None) or cookie_refresh_token
    if raw_token:
        token_service = TokenService(db)
        await token_service.revoke_refresh_token(
            raw_refresh_token=raw_token,
            ip_address=get_client_ip(request),
        )
    _clear_refresh_cookie(response)
    return APIResponse(message="Logged out successfully", data={"logged_out": True})


@router.post(
    "/logout-all",
    response_model=APIResponse[dict],
    summary="Revoke all active refresh token sessions for the current user",
)
async def logout_all(
    request: Request,
    response: Response,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    token_service = TokenService(db)
    revoked_count = await token_service.revoke_all_user_sessions(
        user_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    _clear_refresh_cookie(response)
    return APIResponse(
        message="All user sessions revoked successfully",
        data={"revoked_tokens": revoked_count},
    )


@router.get(
    "/me",
    response_model=APIResponse[AuthUserResponse],
    summary="Get current authenticated user identity and linked OAuth accounts",
)
async def get_auth_me(
    current_user: User = Depends(require_authenticated_user),
) -> APIResponse[AuthUserResponse]:
    return APIResponse(
        message="Authenticated user retrieved",
        data=AuthUserResponse.model_validate(current_user),
    )
