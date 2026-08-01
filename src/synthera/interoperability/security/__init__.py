"""
Interoperability Security — authentication bridge, prompt injection guards,
tenant isolation and RBAC enforcement for all protocol activity.
"""

from synthera.interoperability.security.auth_bridge import (
    AuthBridge, VerifiedClaims, TokenValidator,
)
from synthera.interoperability.security.injection_guard import InjectionGuard
