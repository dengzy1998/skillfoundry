"""Compatibility import for the built-in permission-template library.

Use :mod:`skillfoundry.permissions` for the implementation and public API.
"""

from .permissions import (PermissionProfile, authorize, get_profile, list_profiles, validate_profile)

__all__ = ["PermissionProfile", "authorize", "get_profile", "list_profiles", "validate_profile"]
