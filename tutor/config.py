from __future__ import annotations

import os
import typing as t
from copy import deepcopy

from tutor import env, exceptions, fmt, hooks, plugins, serialize, utils
from tutor.types import Config, ConfigValue, cast_config, get_typed

CONFIG_FILENAME = "config.yml"

# Default value of the MEILISEARCH_URL setting. It is duplicated here from
# config/defaults.yml because loading the configuration defaults is slow. The
# two values are checked to be in sync by the unit tests.
MEILISEARCH_URL_DEFAULT = "http://meilisearch:7700"


def load(root: str) -> Config:
    """
    Load full configuration.

    This will raise an exception if there is no current configuration in the
    project root. A warning will also be printed if the version from disk
    differs from the package version.
    """
    if not os.path.exists(config_path(root)):
        raise exceptions.TutorError(
            "Project root does not exist. Make sure to generate the initial "
            "configuration with `tutor config save --interactive` or `tutor local "
            "launch` prior to running other commands."
        )
    env.check_is_up_to_date(root)
    return load_full(root)


def load_defaults() -> Config:
    """
    Load default configuration.
    """
    config: Config = {}
    update_with_defaults(config)
    return config


def load_minimal(root: str) -> Config:
    """
    Load a minimal configuration composed of the user and the base config.

    This configuration is not suitable for rendering templates, as it is incomplete.
    """
    config = get_user(root)
    update_with_base(config)
    render_full(config)
    return config


def load_full(root: str) -> Config:
    """
    Load a full configuration, with user, base and defaults.

    Return:
        current (dict): params currently saved in config.yml
        defaults (dict): default values of params which might be missing from the
        current config
    """
    config = get_user(root)
    update_with_base(config)
    update_with_defaults(config)
    render_full(config)
    hooks.Actions.CONFIG_LOADED.do(deepcopy(config))
    return config


def update_with_base(config: Config) -> None:
    """
    Add base configuration to the config object.

    Note that configuration entries are unrendered at this point.
    """
    base = get_base()
    merge(config, base)


def update_with_defaults(config: Config) -> None:
    """
    Add default configuration to the config object.

    Note that configuration entries are unrendered at this point.
    """
    defaults = get_defaults()
    merge(config, defaults)


def update_with_env(config: Config) -> None:
    """
    Override config values from environment variables.
    """
    overrides = {}
    for k in config.keys():
        env_var = "TUTOR_" + k
        if env_var in os.environ:
            overrides[k] = serialize.parse(os.environ[env_var])
    config.update(overrides)


def get_user(root: str) -> Config:
    """
    Get the user configuration from the tutor root.

    Overrides from environment variables are loaded as well.
    """
    convert_json2yml(root)
    path = config_path(root)
    config = {}
    if os.path.exists(path):
        config = get_yaml_file(path)
    upgrade_obsolete(config)
    update_with_env(config)

    for name, value in hooks.Filters.CONFIG_USER.iterate():
        config[name] = value
    return config


def get_base() -> Config:
    """
    Load the base configuration.

    Entries in this configuration are unrendered.
    """
    base = get_template("base.yml")
    extra_config: list[tuple[str, ConfigValue]] = []
    extra_config = hooks.Filters.CONFIG_UNIQUE.apply(extra_config)
    extra_config = hooks.Filters.CONFIG_OVERRIDES.apply(extra_config)
    for name, value in extra_config:
        if name in base:
            fmt.echo_alert(
                f"Found conflicting values for setting '{name}': '{value}' or '{base[name]}'"
            )
        base[name] = value
    return base


def get_defaults() -> Config:
    """
    Get default configuration, including from plugins.

    Entries in this configuration are unrendered.
    """
    defaults = dict(hooks.Filters.CONFIG_DEFAULTS.iterate())
    update_with_env(defaults)
    return defaults


@hooks.Filters.CONFIG_DEFAULTS.add(priority=hooks.priorities.HIGH)
def _load_config_defaults_yml(
    items: list[tuple[str, t.Any]],
) -> list[tuple[str, t.Any]]:
    defaults = get_template("defaults.yml")
    items += list(defaults.items())
    return items


def get_template(filename: str) -> Config:
    """
    Get one of the configuration templates.

    Entries in this configuration are unrendered.
    """
    config = serialize.load(env.read_core_template_file("config", filename))
    return cast_config(config)


def get_yaml_file(path: str) -> Config:
    """
    Load config from yaml file.
    """
    with open(path, encoding="utf-8") as f:
        config = serialize.load(f.read())
    return cast_config(config)


def merge(config: Config, base: Config) -> None:
    """
    Merge base values with user configuration. Values are only added if not
    already present.

    Note that this function does not perform the rendering step of the
    configuration entries.
    """
    for key, value in base.items():
        if key not in config:
            config[key] = value


def render_full(config: Config) -> None:
    """
    Fill and render an existing configuration with defaults.

    It is generally necessary to apply this function before rendering templates,
    otherwise configuration entries may not be rendered.
    """
    for key, value in config.items():
        config[key] = env.render_unknown(config, value)


def is_service_activated(config: Config, service: str) -> bool:
    return config["RUN_" + service.upper()] is not False


def upgrade_obsolete(config: Config) -> None:
    # Openedx-specific mysql passwords
    if "MYSQL_PASSWORD" in config:
        config["MYSQL_ROOT_PASSWORD"] = config["MYSQL_PASSWORD"]
        config["OPENEDX_MYSQL_PASSWORD"] = config["MYSQL_PASSWORD"]
        config.pop("MYSQL_PASSWORD")
    if "MYSQL_DATABASE" in config:
        config["OPENEDX_MYSQL_DATABASE"] = config.pop("MYSQL_DATABASE")
    if "MYSQL_USERNAME" in config:
        config["OPENEDX_MYSQL_USERNAME"] = config.pop("MYSQL_USERNAME")
    if "RUN_NOTES" in config:
        if config["RUN_NOTES"]:
            plugins.load("notes")
            save_enabled_plugins(config)
        config.pop("RUN_NOTES")
    if "RUN_XQUEUE" in config:
        if config["RUN_XQUEUE"]:
            plugins.load("xqueue")
            save_enabled_plugins(config)
        config.pop("RUN_XQUEUE")
    if "SECRET_KEY" in config:
        config["OPENEDX_SECRET_KEY"] = config.pop("SECRET_KEY")
    # Replace WEB_PROXY by RUN_CADDY
    if "WEB_PROXY" in config:
        config["RUN_CADDY"] = not config.pop("WEB_PROXY")
    # Rename ACTIVATE_HTTPS to ENABLE_HTTPS
    if "ACTIVATE_HTTPS" in config:
        config["ENABLE_HTTPS"] = config.pop("ACTIVATE_HTTPS")
    # Replace RUN_* variables by RUN_*
    for name in [
        "ACTIVATE_LMS",
        "ACTIVATE_CMS",
        "ACTIVATE_MONGODB",
        "ACTIVATE_MYSQL",
        "ACTIVATE_REDIS",
        "ACTIVATE_SMTP",
    ]:
        if name in config:
            config[name.replace("ACTIVATE_", "RUN_")] = config.pop(name)
    # Replace nginx by caddy
    if "RUN_CADDY" in config:
        config["ENABLE_WEB_PROXY"] = config.pop("RUN_CADDY")
    if "NGINX_HTTP_PORT" in config:
        config["CADDY_HTTP_PORT"] = config.pop("NGINX_HTTP_PORT")
    # Replace uwsgi by granian
    if "OPENEDX_LMS_UWSGI_WORKERS" in config:
        config["OPENEDX_LMS_GRANIAN_WORKERS"] = config.pop("OPENEDX_LMS_UWSGI_WORKERS")
    if "OPENEDX_CMS_UWSGI_WORKERS" in config:
        config["OPENEDX_CMS_GRANIAN_WORKERS"] = config.pop("OPENEDX_CMS_UWSGI_WORKERS")


def convert_json2yml(root: str) -> None:
    """
    Older versions of tutor used to have json config files.
    """
    json_path = os.path.join(root, "config.json")
    if not os.path.exists(json_path):
        return
    if os.path.exists(config_path(root)):
        raise exceptions.TutorError(
            f"Both config.json and {CONFIG_FILENAME} exist in {root}: only one of these files must exist to continue"
        )
    config = get_yaml_file(json_path)
    save_config_file(root, config)
    os.remove(json_path)
    fmt.echo_info(
        f"File config.json detected in {root} and converted to {CONFIG_FILENAME}"
    )


def save_config_file(
    root: str, config: Config, explicit: t.Optional[t.Iterable[str]] = None
) -> None:
    """
    Write the configuration to config.yml.

    The file is not re-generated from scratch: instead, the document that is
    already on disk is modified in place, such that comments, key order and
    hand-written Jinja expressions are all preserved. Only the entries that
    actually changed are written, and the file is left untouched when there is
    nothing to change.

    `explicit` lists the entries that the user set explicitly, for instance with
    `tutor config save --set KEY=VALUE`. Those are always written as literal
    values, even when the file happens to contain a Jinja expression that
    renders to the same result.
    """
    path = config_path(root)
    # The configuration contains secrets: it must be readable by the owner only.
    # Existing files are restricted even when there is nothing to write, and
    # before any secret is written to them. New files are created restricted.
    if os.path.exists(path):
        utils.restrict_permissions(path, 0o600)
    document, layout = load_config_document(path)
    if not update_config_document(document, config, set(explicit or [])):
        # Nothing changed: leave the file alone, mtime included.
        return
    utils.ensure_file_directory_exists(path)
    with open(
        path,
        "w",
        encoding="utf-8",
        opener=lambda p, flags: os.open(p, flags, 0o600),
    ) as of:
        serialize.dump_round_trip(document, of, layout)
    fmt.echo_info(f"Configuration saved to {path}")


def load_config_document(path: str) -> tuple[t.Any, serialize.YamlLayout]:
    """
    Load config.yml as an editable document that remembers its own formatting.

    An empty document is returned when the file does not exist yet, or when it
    does not hold a mapping.
    """
    if not os.path.exists(path):
        return serialize.empty_document(), serialize.YamlLayout()
    with open(path, encoding="utf-8") as f:
        document, layout = serialize.load_round_trip(f.read())
    if not isinstance(document, dict):
        return serialize.empty_document(), layout
    return document, layout


def update_config_document(document: t.Any, config: Config, explicit: set[str]) -> bool:
    """
    Apply `config` to an existing config.yml document, in place.

    Return True if the document was modified, and thus needs to be written back
    to disk.
    """
    changed = False
    for key, value in config.items():
        if key not in document:
            # New entry: append it at the end of the document.
            document[key] = value
            changed = True
            continue
        if document[key] == value:
            continue
        if key not in explicit and is_stable_expression(config, document[key]):
            # The file holds a Jinja expression that is re-evaluated on every
            # load, so the value we have in memory is derived data: saving it
            # would replace the expression by one of its results. Leave it be.
            continue
        document[key] = value
        changed = True
    for key in [key for key in document if key not in config]:
        del document[key]
        changed = True
    return changed


def is_stable_expression(config: Config, raw_value: t.Any) -> bool:
    """
    Check whether `raw_value`, as read from config.yml, is a Jinja expression
    that always renders to the same result.

    This is what allows a hand-written entry such as:

        CMS_HOST: "studio.{{ LMS_HOST }}"

    to survive a save, instead of being flattened to its result. Expressions
    that render to something different every time, such as
    "{{ 24|random_string }}", are not stable: those are frozen to a literal,
    which is how generated secrets have always behaved.

    Rendering happens against the final configuration, so an expression that
    points at another entry keeps working even when that other entry just
    changed.
    """
    try:
        rendered = env.render_unknown(config, raw_value)
        if rendered == raw_value:
            # Not an expression at all, just a plain value.
            return False
        return bool(rendered == env.render_unknown(config, raw_value))
    except exceptions.TutorError:
        return False


def config_path(root: str) -> str:
    return os.path.join(root, CONFIG_FILENAME)


# Key name under which plugins are listed
PLUGINS_CONFIG_KEY = "PLUGINS"


def enable_plugins(config: Config) -> None:
    """
    Enable all plugins listed in the configuration.
    """
    plugins.load_all(get_enabled_plugins(config))


def get_enabled_plugins(config: Config) -> list[str]:
    """
    Return the list of plugins that are enabled, as per the configuration. Note that
    this may differ from the list of loaded plugins. For instance when a plugin is
    present in the configuration but it's not installed.
    """
    return get_typed(config, PLUGINS_CONFIG_KEY, list, [])


def save_enabled_plugins(config: Config) -> None:
    """
    Save the list of enabled plugins.

    Plugins are deduplicated by name.
    """
    config[PLUGINS_CONFIG_KEY] = list(plugins.iter_loaded())


@hooks.Actions.PROJECT_ROOT_READY.add()
def _enable_plugins(root: str) -> None:
    """
    Enable plugins that are listed in the user configuration.
    """
    config = load_minimal(root)
    enable_plugins(config)


# This is run with a very high priority such that it is called before the plugin hooks
# are actually cleared.
@hooks.Actions.PLUGIN_UNLOADED.add(priority=hooks.priorities.HIGH - 1)
def _remove_plugin_config_overrides_on_unload(
    plugin: str, _root: str, config: Config
) -> None:
    # Find the configuration entries that were overridden by the plugin and
    # remove them from the current config
    for key, _value in hooks.Filters.CONFIG_OVERRIDES.iterate_from_context(
        hooks.Contexts.app(plugin).name
    ):
        value = config.pop(key, None)
        value = env.render_unknown(config, value)
        fmt.echo_info(f"    config - removing entry: {key}={value}")


@hooks.Actions.PLUGIN_UNLOADED.add(priority=hooks.priorities.LOW)
def _update_enabled_plugins_on_unload(_plugin: str, _root: str, config: Config) -> None:
    """
    Update the list of enabled plugins.

    Note that this action must be performed after the plugin has been unloaded, hence the low priority.
    """
    save_enabled_plugins(config)


@hooks.Actions.CONFIG_LOADED.add()
def _check_meilisearch_url(config: Config) -> None:
    """
    Warn the user in case Meilisearch is not run by Tutor while MEILISEARCH_URL
    still points at the Tutor-managed instance.

    Meilisearch is a required component of the Open edX platform: RUN_MEILISEARCH=false
    does not disable it, it only indicates that it is hosted externally.
    """
    if get_typed(config, "RUN_MEILISEARCH", bool, True):
        return
    if get_typed(config, "MEILISEARCH_URL", str, "") == MEILISEARCH_URL_DEFAULT:
        fmt.echo_alert(
            f'Warning: RUN_MEILISEARCH=false, but MEILISEARCH_URL is still set to its default value "{MEILISEARCH_URL_DEFAULT}". '
            "Meilisearch is a required component of the Open edX platform, so RUN_MEILISEARCH=false only means that it is hosted "
            "externally. Set MEILISEARCH_URL to the URL of an existing, preconfigured Meilisearch instance, or set "
            "RUN_MEILISEARCH=true to have Tutor run its own."
        )
