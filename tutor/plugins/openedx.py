from __future__ import annotations

import os
import re
import typing as t

import jinja2

from tutor import bindmount, exceptions, fmt, hooks
from tutor.__about__ import __version_suffix__
from tutor.plugins.base import PLUGINS_ROOT


@hooks.Actions.PROJECT_ROOT_READY.add(priority=hooks.priorities.HIGH)
def _migrate_obsolete_nightly_root(root: str) -> None:
    """
    Since Tutor switched from the "nightly" branch to the "main" branch, we
    automatically migrate data from the project root and the plugins root.

    REMOVE-AFTER-V20: migrate this code to the sumac upgrade commands.
    """

    # Run it for old nightly only
    if __version_suffix__ != "main":
        return

    # Migrate the project root
    nightly_root = os.path.join(os.path.dirname(root), "tutor-nightly")
    if os.path.exists(nightly_root) and not os.path.exists(root):
        fmt.echo_alert(
            f"Migrating legacy nightly root from {nightly_root} to {root}..."
        )
        os.rename(nightly_root, root)

    # Migrate the plugins root
    nightly_plugins_root = os.path.join(
        os.path.dirname(PLUGINS_ROOT), "tutor-nightly-plugins"
    )
    if os.path.exists(nightly_plugins_root) and not os.path.exists(PLUGINS_ROOT):
        fmt.echo_alert(
            f"Migrating legacy nightly plugins root from {nightly_plugins_root} to {PLUGINS_ROOT}..."
        )
        os.rename(nightly_plugins_root, PLUGINS_ROOT)


_SMOKE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "tests", "smoke")
)

with hooks.Contexts.app("lms").enter():
    hooks.Filters.TESTS.add_items(
        [
            ("lms", "smoke", os.path.join(_SMOKE_DIR, "test_lms.py")),
            ("lms", "smoke", os.path.join(_SMOKE_DIR, "test_auth.py")),
            ("lms", "smoke", os.path.join(_SMOKE_DIR, "test_users.py")),
        ]
    )

# test_courses.py must run before test_enrollment.py: the smoke_course_id fixture
# checks the course exists via the LMS API and skips if it gets a 404. The course
# is created by TestCreateCourse in test_courses.py.
with hooks.Contexts.app("cms").enter():
    hooks.Filters.TESTS.add_items(
        [
            ("cms", "smoke", os.path.join(_SMOKE_DIR, "test_courses.py")),
        ]
    )

with hooks.Contexts.app("lms").enter():
    hooks.Filters.TESTS.add_items(
        [
            ("lms", "smoke", os.path.join(_SMOKE_DIR, "test_enrollment.py")),
        ]
    )


@hooks.Filters.CONFIG_DEFAULTS.add()
def _set_openedx_common_version_in_main(
    items: list[tuple[str, t.Any]],
) -> list[tuple[str, t.Any]]:
    if __version_suffix__ == "main":
        items.append(("OPENEDX_COMMON_VERSION", "master"))
    return items


@hooks.Filters.APP_PUBLIC_HOSTS.add()
def _edx_platform_public_hosts(
    hosts: list[str], context_name: t.Literal["local", "dev"]
) -> list[str]:
    if context_name == "dev":
        hosts += ["{{ LMS_HOST }}:8000", "{{ CMS_HOST }}:8001"]
    else:
        hosts += ["{{ LMS_HOST }}", "{{ CMS_HOST }}"]
    return hosts


@hooks.Filters.APP_PUBLIC_HOSTS.add()
def _meilisearch_public_hosts(
    hosts: list[str], context_name: t.Literal["local", "dev"]
) -> list[str]:
    if context_name == "dev":
        hosts.append("{{ MEILISEARCH_PUBLIC_URL.split('://')[1] }}:7700")
    else:
        hosts.append("{{ MEILISEARCH_PUBLIC_URL.split('://')[1] }}")
    return hosts


@hooks.Filters.IMAGES_BUILD_MOUNTS.add()
def _mount_edx_platform_build(
    volumes: list[tuple[str, str]], path: str
) -> list[tuple[str, str]]:
    """
    Automatically add an edx-platform repo from the host to the build context whenever
    it is added to the `MOUNTS` setting.
    """
    if os.path.basename(path) in ["edx-platform", "openedx-platform"]:
        volumes += [
            ("openedx", "edx-platform"),
            ("openedx-dev", "edx-platform"),
        ]
    return volumes


@hooks.Filters.COMPOSE_MOUNTS.add()
def _mount_edx_platform_compose(
    volumes: list[tuple[str, str]], name: str
) -> list[tuple[str, str]]:
    """
    When mounting edx-platform with `tutor mounts add /path/to/edx-platform`,
    bind-mount the host repo in the lms/cms containers.
    """
    if name in ["edx-platform", "openedx-platform"]:
        path = "/openedx/edx-platform"
        volumes.append(("openedx", path))
    return volumes


# Auto-magically bind-mount xblock directories and some common dependencies.
hooks.Filters.MOUNTED_DIRECTORIES.add_items(
    [
        ("openedx", r".*[xX][bB]lock.*"),
        ("openedx", "edx-enterprise"),
        ("openedx", "edx-ora2"),
        ("openedx", "edx-search"),
        (
            "openedx",
            r"openedx-(?!platform)(.*)",
        ),  # any openedx-* repo except openedx-platform
        ("openedx", "opaque-keys"),
        ("openedx", r"platform-plugin-.*"),
    ]
)


@hooks.Filters.MOUNTED_DIRECTORIES.add(priority=hooks.priorities.LOW)
def _add_openedx_dev_mounted_python_packages(
    image_regex: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """
    Automatically add python packages to "openedx-dev" if they are already in the
    "openedx" image.
    """
    for image, regex in image_regex:
        if image == "openedx":
            image_regex.append(("openedx-dev", regex))
    return image_regex


@hooks.Filters.IMAGES_BUILD_MOUNTS.add()
def _mount_python_requirements_build(
    volumes: list[tuple[str, str]], path: str
) -> list[tuple[str, str]]:
    """
    Automatically bind-mount directories that match MOUNTED_DIRECTORIES at build-time.
    These directories are mounted in the "mnt-{name}" layer.
    """
    name = os.path.basename(path)
    for image_name, regex in hooks.Filters.MOUNTED_DIRECTORIES.iterate():
        if re.match(regex, name):
            volumes.append((image_name, f"mnt-{name}"))
    return list(set(volumes))


@hooks.Filters.COMPOSE_MOUNTS.add()
def _mount_edx_platform_python_requirements_compose(
    volumes: list[tuple[str, str]], folder_name: str
) -> list[tuple[str, str]]:
    """
    Automatically bind-mount edx-platform Python requirements at runtime.
    """
    for image_name, regex in hooks.Filters.MOUNTED_DIRECTORIES.iterate():
        if re.match(regex, folder_name):
            # Bind-mount requirement
            volumes.append((image_name, f"/mnt/{folder_name}"))
    return list(set(volumes))


def iter_mounted_directories(mounts: list[str], image_name: str) -> t.Iterator[str]:
    """
    Parse the list of mounted directories and yield the directory names that are for
    the request image. Returned names are sorted in alphabetical order.
    """
    mounted_dirnames: set[str] = set()
    for mount in mounts:
        for _service, host_path, _container_path in bindmount.parse_mount(mount):
            dirname = os.path.basename(host_path)
            if is_directory_mounted(image_name, dirname):
                mounted_dirnames.add(dirname)
                break

    yield from sorted(mounted_dirnames)


def is_directory_mounted(image_name: str, dirname: str) -> bool:
    for name, regex in hooks.Filters.MOUNTED_DIRECTORIES.iterate():
        if name == image_name and re.match(regex, dirname):
            return True
    return False


hooks.Filters.ENV_TEMPLATE_VARIABLES.add_item(
    ("iter_mounted_directories", iter_mounted_directories)
)


hooks.Filters.LMS_WORKER_COMMAND.add_items(
    [
        "celery",
        "--app=lms.celery",
        "worker",
        "--loglevel=info",
        "--hostname=edx.lms.core.default.%h",
        "--queues=edx.lms.core.default,edx.lms.core.high,edx.lms.core.high_mem",
        "--max-tasks-per-child=100",
        "--prefetch-multiplier=1",
        "--without-gossip",
        "--without-mingle",
    ]
)


hooks.Filters.CMS_WORKER_COMMAND.add_items(
    [
        "celery",
        "--app=cms.celery",
        "worker",
        "--loglevel=info",
        "--hostname=edx.cms.core.default.%h",
        "--queues=edx.cms.core.default,edx.cms.core.high,edx.cms.core.low",
        "--max-tasks-per-child=100",
        "--prefetch-multiplier=1",
        "--without-gossip",
        "--without-mingle",
    ]
)


def iter_cms_celery_parameters() -> t.Iterator[str]:
    yield from hooks.Filters.CMS_WORKER_COMMAND.iterate()


def iter_lms_celery_parameters() -> t.Iterator[str]:
    yield from hooks.Filters.LMS_WORKER_COMMAND.iterate()


hooks.Filters.ENV_TEMPLATE_VARIABLES.add_items(
    [
        ("iter_cms_celery_parameters", iter_cms_celery_parameters),
        ("iter_lms_celery_parameters", iter_lms_celery_parameters),
    ]
)


# Options of the "create_dot_application" management command, as keys of the
# OPENEDX_OAUTH2_APPLICATIONS items.
_OAUTH2_APPLICATION_STRING_OPTIONS = {
    "client_id": "--client-id",
    "client_secret": "--client-secret",
    "grant_type": "--grant-type",
    "redirect_uris": "--redirect-uris",
    "scopes": "--scopes",
}
_OAUTH2_APPLICATION_BOOL_OPTIONS = {
    "public": "--public",
    "skip_authorization": "--skip-authorization",
}
# Options of the "manage_user" management command, as keys of the
# OPENEDX_SERVICE_USERS items.
_SERVICE_USER_BOOL_OPTIONS = {
    "staff": "--staff",
    "superuser": "--superuser",
    "unusable_password": "--unusable-password",
}


def has_lms_init_items(context_name: t.Optional[str] = None) -> bool:
    """
    Return True if there are service users, OAuth2 applications or waffle flags to
    create in the given context.
    """
    for items in (
        hooks.Filters.OPENEDX_SERVICE_USERS.iterate_from_context(context_name),
        hooks.Filters.OPENEDX_OAUTH2_APPLICATIONS.iterate_from_context(context_name),
        hooks.Filters.OPENEDX_WAFFLE_FLAGS.iterate_from_context(context_name),
    ):
        for _item in items:
            return True
    return False


def lms_init_script_template(context_name: t.Optional[str] = None) -> str:
    """
    Python code that creates all service users, OAuth2 applications and waffle flags
    in the LMS. It is meant to be run with `./manage.py lms shell`, such that Django is
    only booted once. `call_command` must be imported.

    The result is a Jinja template: string values from the filters may contain
    templates themselves, and they are rendered as Python string literals with
    `{% filter tutor_python_str %}` (see `openedx_lms_init_script`).
    """
    lines: list[str] = []

    users = list(hooks.Filters.OPENEDX_SERVICE_USERS.iterate_from_context(context_name))
    if users:
        lines.append("from django.contrib.auth import get_user_model")
    for user in users:
        user = _copy_dict(user, "OPENEDX_SERVICE_USERS")
        username = _pop_required(user, "username", "OPENEDX_SERVICE_USERS")
        email = user.pop("email", f"{username}@openedx")
        username_str = _py_str(username, "OPENEDX_SERVICE_USERS", "username")
        email_str = _py_str(email, "OPENEDX_SERVICE_USERS", "email")
        args = [username_str, email_str]
        args += _pop_bool_options(
            user, _SERVICE_USER_BOOL_OPTIONS, "OPENEDX_SERVICE_USERS"
        )
        _check_no_extra_keys(user, "OPENEDX_SERVICE_USERS")
        lines.append(f"print('Service user:', {username_str})")
        # manage_user fails when the user exists with a different email, and it never
        # updates the email: fix it first.
        lines.append(
            f"get_user_model().objects.filter(username={username_str})"
            f".exclude(email={email_str}).update(email={email_str})"
        )
        lines.append(_call_command("manage_user", args))

    for application in hooks.Filters.OPENEDX_OAUTH2_APPLICATIONS.iterate_from_context(
        context_name
    ):
        application = _copy_dict(application, "OPENEDX_OAUTH2_APPLICATIONS")
        name = _pop_required(application, "name", "OPENEDX_OAUTH2_APPLICATIONS")
        username = _pop_required(application, "user", "OPENEDX_OAUTH2_APPLICATIONS")
        args = [repr("--update")]
        for key, option in _OAUTH2_APPLICATION_STRING_OPTIONS.items():
            if key in application:
                value = application.pop(key)
                # "--option=value" such that values that start with "-" are not
                # parsed as options.
                args.append(
                    _py_str(
                        value, "OPENEDX_OAUTH2_APPLICATIONS", key, prefix=f"{option}="
                    )
                )
        args += _pop_bool_options(
            application, _OAUTH2_APPLICATION_BOOL_OPTIONS, "OPENEDX_OAUTH2_APPLICATIONS"
        )
        _check_no_extra_keys(application, "OPENEDX_OAUTH2_APPLICATIONS")
        name_str = _py_str(name, "OPENEDX_OAUTH2_APPLICATIONS", "name")
        args.append(name_str)
        args.append(_py_str(username, "OPENEDX_OAUTH2_APPLICATIONS", "user"))
        lines.append(f"print('OAuth2 application:', {name_str})")
        lines.append(_call_command("create_dot_application", args))

    flags = list(hooks.Filters.OPENEDX_WAFFLE_FLAGS.iterate_from_context(context_name))
    if flags:
        lines.append("from waffle import get_waffle_flag_model")
        for flag in flags:
            if not (isinstance(flag, (tuple, list)) and len(flag) == 2):
                raise exceptions.TutorError(
                    f"Invalid OPENEDX_WAFFLE_FLAGS item: expected a (name, everyone) tuple, got {flag!r}"
                )
            name, everyone = flag
            if not isinstance(everyone, bool):
                raise exceptions.TutorError(
                    f"Invalid OPENEDX_WAFFLE_FLAGS item for '{name}': expected a boolean, got {everyone!r}"
                )
            name_str = _py_str(name, "OPENEDX_WAFFLE_FLAGS", "name")
            lines.append(f"print('Waffle flag:', {name_str})")
            lines.append(
                f"if not get_waffle_flag_model().objects.filter(name={name_str}).exists():"
            )
            option = "--everyone" if everyone else "--deactivate"
            lines.append(
                "    "
                + _call_command(
                    "waffle_flag", [name_str, repr("--create"), repr(option)]
                )
            )

    return "\n".join(lines)


@jinja2.pass_context
def openedx_lms_init_script(
    context: jinja2.runtime.Context, limit: t.Optional[str] = None
) -> str:
    """
    Template function that renders the output of `lms_init_script_template`. When
    `limit` is defined, only the items from that app are included.
    """
    context_name = hooks.Contexts.app(limit).name if limit else None
    template = lms_init_script_template(context_name)
    # Python's repr is a valid Python string literal for any string, unlike the JSON
    # strings produced by `tojson`, which encode non-BMP characters as surrogate pairs.
    # Note that overlay() shares the filters dict with its parent, so we copy it.
    environment = context.environment.overlay()
    environment.filters = {**environment.filters, "tutor_python_str": repr}
    try:
        return environment.from_string(template).render(context.get_all())
    except jinja2.exceptions.TemplateSyntaxError as e:
        raise exceptions.TutorError(
            "Template syntax error in the OPENEDX_SERVICE_USERS, "
            f"OPENEDX_OAUTH2_APPLICATIONS or OPENEDX_WAFFLE_FLAGS items: {e.message}"
        ) from e


hooks.Filters.ENV_TEMPLATE_VARIABLES.add_item(
    ("openedx_lms_init_script", openedx_lms_init_script)
)


def _call_command(command: str, args: list[str]) -> str:
    return f"call_command({command!r}, {', '.join(args)})"


def _copy_dict(item: t.Any, filter_name: str) -> dict[str, t.Any]:
    if not isinstance(item, dict):
        raise exceptions.TutorError(
            f"Invalid {filter_name} item: expected a dict, got {item!r}"
        )
    return dict(item)


def _py_str(value: t.Any, filter_name: str, key: str, prefix: str = "") -> str:
    """
    Return a Jinja template that renders `prefix + value` as a Python string literal.
    """
    if not isinstance(value, str):
        raise exceptions.TutorError(
            f"Invalid '{key}' in {filter_name} item: expected a string, got {value!r}"
        )
    return "{% filter tutor_python_str %}" + prefix + value + "{% endfilter %}"


def _pop_required(item: dict[str, t.Any], key: str, filter_name: str) -> str:
    if key not in item:
        raise exceptions.TutorError(
            f"Missing required key '{key}' in {filter_name} item: {item!r}"
        )
    value: str = item.pop(key)
    return value


def _pop_bool_options(
    item: dict[str, t.Any], options: dict[str, str], filter_name: str
) -> list[str]:
    args = []
    for key, option in options.items():
        value = item.pop(key, False)
        if not isinstance(value, bool):
            raise exceptions.TutorError(
                f"Invalid '{key}' in {filter_name} item: expected a boolean, got {value!r}"
            )
        if value:
            args.append(repr(option))
    return args


def _check_no_extra_keys(item: dict[str, t.Any], filter_name: str) -> None:
    if item:
        raise exceptions.TutorError(
            f"Unknown keys in {filter_name} item: {', '.join(sorted(item))}"
        )
