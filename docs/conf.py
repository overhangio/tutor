from __future__ import annotations

import io
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import docutils
import docutils.parsers.rst

# -- Project information -----------------------------------------------------

project = "Tutor"
copyright = ""
author = "Edly"

# The short X.Y version
version = ""
# The full version, including alpha/beta/rc tags
release = ""


# -- General configuration ---------------------------------------------------
extensions = []
templates_path = ["_templates"]
source_suffix = ".rst"
master_doc = "index"
language = "en"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
pygments_style = None

# Autodocumentation of modules
extensions.append("sphinx.ext.autodoc")
autodoc_typehints = "description"
# For the life of me I can't get the docs to compile in nitpicky mode without these
# ignore statements. You are most welcome to try and remove them.
# To make matters worse, some ignores are only required for some versions of Python,
# from 3.8 to 3.10...
nitpick_ignore = [
    # Sphinx does not handle ParamSpec arguments
    ("py:class", "T.args"),
    ("py:class", "T.kwargs"),
    ("py:class", "T2.args"),
    ("py:class", "T2.kwargs"),
    # Sphinx doesn't know about the following classes
    ("py:class", "click.Command"),
    ("py:class", "t.Any"),
    ("py:class", "t.Callable"),
    ("py:class", "t.Iterator"),
    ("py:class", "t.Optional"),
    # python 3.10
    ("py:class", "NoneType"),
    ("py:class", "click.core.Command"),
    # Python 3.12
    ("py:class", "FilterCallbackFunc"),
    # Sphinx internals that may leak through rendered type hints
    ("py:class", "TypeAliasForwardRef"),
    # ParamSpec objects are not classes but may be referenced as such
    ("py:class", "tutor.core.hooks.actions.T"),
    ("py:class", "typing_extensions.ParamSpec"),
    # Python 3.14: TypeVar references in autodoc are emitted as py:obj with
    # the `typing.~T` short-name form, which has no resolvable target.
    ("py:obj", "typing.~T"),
    ("py:obj", "typing.~T2"),
]

# Even outside nitpicky mode, some type-hint rendering can produce "ref.class"
# warnings for typing-related objects that are not meaningfully documentable here.
# These warnings are not actionable for Tutor maintainers and would otherwise fail
# the build because `make docs` runs with `-W`.
suppress_warnings = ["ref.class"]
# Resolve type aliases here
# https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html#confval-autodoc_type_aliases
autodoc_type_aliases: dict[str, str] = {
    # python 3.10
    # ParamSpec instances (like `tutor.core.hooks.actions.T`) are not classes, and Sphinx
    # will attempt to resolve them as `py:class` when rendering type hints. Point to the
    # ParamSpec type itself to avoid unresolved references.
    "T": "typing_extensions.ParamSpec",
    "T2": "tutor.core.hooks.filters.T2",
    # # python 3.12
    "L": "tutor.core.hooks.filters.L",
    "FilterCallbackFunc": "tutor.core.hooks.filters.FilterCallbackFunc",
    # https://stackoverflow.com/questions/73223417/type-aliases-in-type-hints-are-not-preserved
    # https://github.com/sphinx-doc/sphinx/issues/10455
    # https://github.com/sphinx-doc/sphinx/issues/10785
    # https://github.com/emdgroup/baybe/pull/67
    "Action": "tutor.core.hooks.actions.Action",
    "Filter": "tutor.core.hooks.filters.Filter",
    # Python 3.14
    "ActionCallbackFunc": "tutor.core.hooks.actions.ActionCallbackFunc",
}


# -- Sphinx-Click configuration
# https://sphinx-click.readthedocs.io/
extensions.append("sphinx_click")

# -- Redirects for pages that were moved or removed
# https://github.com/sphinx-contrib/sphinx-reredirects
extensions.append("sphinx_reredirects")
extensions.append("sphinx_llms_txt")
redirects = {
    # Removed top-level pages
    "install": "gettingstarted/installation.html",
    "intro": "index.html",
    "gettingstarted": "gettingstarted/quickstart.html",
    # Renamed top-level pages
    "dev": "developing/openedx.html",
    "quickstart": "gettingstarted/quickstart.html",
    "whatnext": "gettingstarted/whatsnext.html",
    # download/ → gettingstarted/download/
    "download/binary": "../gettingstarted/download/binary.html",
    "download/pip": "../gettingstarted/download/pip.html",
    # tutorials/ → developing/  (development-focused tutorials)
    "tutorials/nightly": "../developing/nightly.html",
    "tutorials/plugin": "../developing/plugins/creating.html",
    "tutorials/theming": "../developing/themes.html",
    # tutorials/ → sysadmin/  (operations-focused tutorials)
    "tutorials/index": "../sysadmin/index.html",
    "tutorials/arm64": "../sysadmin/arm64.html",
    "tutorials/datamigration": "../sysadmin/datamigration.html",
    "tutorials/edx-platform": "../sysadmin/edx-platform.html",
    "tutorials/edx-platform-settings": "../sysadmin/edx-platform.html",
    "tutorials/google-smtp": "../configuration.html#using-google-mail-as-an-smtp-server",
    "tutorials/main": "../developing/main.html",
    "tutorials/multiplatforms": "../sysadmin/multiplatforms.html",
    "tutorials/oldreleases": "../sysadmin/oldreleases.html",
    "tutorials/podman": "../sysadmin/podman.html",
    "tutorials/portainer": "../sysadmin/portainer.html",
    "tutorials/proxy": "../sysadmin/proxy.html",
    "tutorials/scale": "../sysadmin/scale.html",
    # plugins/ restructured
    "plugins/intro": "../plugins/index.html",
    "plugins/examples": "../developing/plugins/examples.html",
    # plugins/v0/ → developing/legacy/
    "plugins/v0/api": "../../developing/legacy/api.html",
    "plugins/v0/gettingstarted": "../../developing/legacy/gettingstarted.html",
    "plugins/v0/index": "../../developing/legacy/index.html",
    "plugins/v0/legacy": "../../developing/legacy/legacy.html",
    # reference/ restructured
    "reference/index": "../reference/cli/index.html",
    "reference/indexes": "../developing/plugins/indexes.html",
    "reference/patches": "../reference/patches/index.html",
}
# This is to avoid the addition of the local username to the docs
os.environ["HOME"] = "~"
# Make sure that sphinx-click can find the tutor module
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

# -- Options for HTML output -------------------------------------------------
html_baseurl = "https://docs.tutor.edly.io/"
html_theme = "sphinx_rtd_theme"
html_theme_options = {
    "logo_only": True,
    "style_nav_header_background": "#EFEFEF",
}
html_context = {
    "display_github": True,
    "github_user": "overhangio",
    "github_repo": "tutor",
    "github_version": "release",
    "conf_py_path": "/docs/",
}
html_static_path = ["img"]

# Custom settings
html_logo = "https://overhang.io/static/img/tutor-logo.svg"
html_favicon = "./img/favicon.png"
html_show_sourcelink = False
html_copy_source = False
html_display_github = True
html_show_sphinx = False
html_github_user = "overhangio"
html_github_repo = "tutor"
# Images do not link to themselves
html_scaled_image_link = False
html_show_copyright = False

llms_txt_title = "Tutor"
llms_txt_summary = (
    Path(__file__).with_name("llms-summary.txt").read_text(encoding="utf-8").strip()
)
llms_txt_uri_template = "{base_url}{docname}.html"
llms_txt_exclude = ["search", "genindex"]
llms_txt_full_file = False

# Custom variables
here = os.path.abspath(os.path.dirname(__file__))
about: Dict[str, str] = {}
with io.open(
    os.path.join(here, "..", "tutor", "__about__.py"), "rt", encoding="utf-8"
) as f:
    exec(f.read(), about)
rst_prolog = f"""
.. |tutor_version| replace:: {about["__version__"]}

.. meta::
   :author: Edly
   :description: Tutor is the official Open edX distribution, maintained by Edly.
   :keywords: tutor, open-edx, openedx, edly, edly-tutor, open-edx-installer, openedx-distribution
"""


# Custom directives
def youtube(
    _name: Any,
    _args: Any,
    _options: Any,
    content: List[str],
    _lineno: Any,
    _content_offset: Any,
    _block_text: Any,
    _state: Any,
    _state_machine: Any,
) -> Any:
    """Restructured text extension for inserting youtube embedded videos"""
    if not content:
        return []
    video_id = content[0]
    return [
        docutils.nodes.raw(
            "",
            f"""
<iframe width="560" height="315"
    src="https://www.youtube-nocookie.com/embed/{video_id}"
    frameborder="0"
    allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture" allowfullscreen>
</iframe>""",
            format="html",
        )
    ]


# Tutor's own extension
sys.path.append(os.path.join(os.path.dirname(__file__), "_ext"))
extensions.append("tutordocs")


setattr(youtube, "content", True)
docutils.parsers.rst.directives.register_directive("youtube", youtube)  # type: ignore
