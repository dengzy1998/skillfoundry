import pytest

from skillfoundry.permissions import (
    PermissionProfile,
    authorize,
    get_profile,
    list_profiles,
    validate_profile,
)


PROFILE_NAMES = [profile.name for profile in list_profiles()]


def test_four_profiles_are_ordered_and_valid():
    assert PROFILE_NAMES == ["read-only-analyst", "contributor", "maintainer", "admin"]
    assert all(not validate_profile(profile) for profile in list_profiles())


@pytest.mark.parametrize("profile", PROFILE_NAMES)
def test_every_profile_denies_by_default(profile):
    assert not authorize(profile, "filesystem.read", "outside/secret.txt")
    assert not authorize(profile, "filesystem.write", "outside/secret.txt")
    assert not authorize(profile, "network", "https://untrusted.example.test/path")
    assert not authorize(profile, "env", "AWS_SECRET_ACCESS_KEY")
    assert not authorize(profile, "command", "sudo")
    assert not authorize(profile, "unknown-operation", "anything")


@pytest.mark.parametrize("profile", PROFILE_NAMES)
@pytest.mark.parametrize("path", ["/etc/passwd", "workspace/../outside", "workspace\\outside", "~/secret"])
def test_every_profile_rejects_path_escape(profile, path):
    assert not authorize(profile, "read", path)
    assert not authorize(profile, "write", path)


def test_read_only_analyst_scope():
    assert authorize("read-only-analyst", "read", "workspace/input/report.csv")
    assert not authorize("read-only-analyst", "write", "workspace/input/report.csv")
    assert not authorize("read-only-analyst", "read", "workspace/output/report.csv")


def test_contributor_scope_and_escalation_denials():
    assert authorize("contributor", "read", "workspace/src/app.py")
    assert authorize("contributor", "write", "workspace/output/report.json")
    assert authorize("contributor", "command", "python3")
    assert not authorize("contributor", "write", "workspace/src/app.py")
    assert not authorize("contributor", "command", "git")
    assert not authorize("contributor", "network", "pypi.org")


def test_maintainer_scopes_are_explicit():
    assert authorize("maintainer", "write", "workspace/src/app.py")
    assert authorize("maintainer", "write", "workspace/tests/test_app.py")
    assert authorize("maintainer", "network", "api.python.org")
    assert authorize("maintainer", "env", "CI")
    assert authorize("maintainer", "command", "git")
    assert not authorize("maintainer", "write", "workspace/secrets.txt")
    assert not authorize("maintainer", "network", "evil.example.test")
    assert not authorize("maintainer", "env", "AWS_ACCESS_KEY_ID")
    assert not authorize("maintainer", "command", "gh")


def test_admin_is_broad_only_inside_declared_boundaries():
    assert authorize("admin", "read", "workspace/anything/file.txt")
    assert authorize("admin", "write", "workspace/anything/file.txt")
    assert authorize("admin", "network", "any-host.example")
    assert authorize("admin", "command", "gh")
    assert not authorize("admin", "read", "/etc/shadow")
    assert not authorize("admin", "write", "workspace/../etc/shadow")
    assert not authorize("admin", "command", "sudo")


@pytest.mark.parametrize(
    "profile",
    [
        PermissionProfile("bad", "bad", filesystem_read=("/",)),
        PermissionProfile("bad", "bad", filesystem_write=("workspace/../outside",)),
        PermissionProfile("bad", "bad", network=("https://evil.test",)),
        PermissionProfile("bad", "bad", network=("*evil.test",)),
        PermissionProfile("bad", "bad", network=("api.*.test",)),
        PermissionProfile("bad", "bad", env=("not-valid",)),
        PermissionProfile("bad", "bad", commands=("sudo -n",)),
    ],
)
def test_custom_profiles_reject_unsafe_scopes(profile):
    assert validate_profile(profile)
    assert not authorize(profile, "read", "workspace/input/file.txt")


def test_unknown_profile_fails_closed():
    assert not authorize("does-not-exist", "read", "workspace/input/file.txt")
    with pytest.raises(KeyError):
        get_profile("does-not-exist")


@pytest.mark.parametrize(
    "mapping",
    [
        {},
        {"name": "custom", "description": "test", "env": "SECRET"},
        {"name": None, "description": None, "commands": 3},
    ],
)
def test_malformed_profile_mappings_return_validation_errors(mapping):
    assert validate_profile(mapping)
    assert not authorize(mapping, "read", "workspace/input/file.txt")


def test_malformed_profile_objects_return_validation_errors():
    malformed = PermissionProfile(None, None, filesystem_read="workspace/**")
    assert validate_profile(malformed)
    assert not authorize(malformed, "read", "workspace/input/file.txt")
    assert not malformed.allows("read", "workspace/input/file.txt")


def test_manifest_permissions_are_serializable():
    permissions = get_profile("maintainer").permissions
    assert permissions["network"]["allow"] == ["github.com", "pypi.org", "*.python.org"]
    assert permissions["filesystem"]["write"] == ["workspace/src/**", "workspace/tests/**", "workspace/docs/**"]
