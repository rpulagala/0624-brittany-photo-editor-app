"""Auth + RBAC dependencies.

Session/JWT verification is delegated to the auth provider (Clerk or Auth0):
this module decodes the verified token claims and maps them to a local
`CurrentUser`. It does not implement password storage, MFA, or token issuance
— those are the provider's responsibility per project-plan.md section 5.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)


class Role(StrEnum):
    ADMIN = "admin"
    STYLIST = "stylist"
    FRONT_DESK = "front_desk"
    CUSTOMER = "customer"


@dataclass
class CurrentUser:
    id: uuid.UUID
    role: Role
    email: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Verify the bearer token against the configured auth provider and
    return the resolved local user. Placeholder until Clerk/Auth0 JWKS
    verification is wired up.
    """
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing credentials")
    raise HTTPException(
        status.HTTP_501_NOT_IMPLEMENTED,
        "Auth provider integration not yet configured",
    )


def require_role(*allowed_roles: Role) -> Callable[[CurrentUser], CurrentUser]:
    """FastAPI dependency factory enforcing RBAC on a route.

    Usage: `current_user: CurrentUser = Depends(require_role(Role.ADMIN))`
    """

    def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Role '{user.role}' is not permitted to perform this action",
            )
        return user

    return dependency
