# syntax=docker/dockerfile:1
###### Minimal image with base system requirements for most stages
FROM docker.io/ubuntu:24.04 AS minimal
LABEL maintainer="Overhang.io <contact@overhang.io>"

ENV DEBIAN_FRONTEND=noninteractive

# Delete default UID=1000 `ubuntu` user to ensure we can use id 1000 for app user
RUN userdel -r ubuntu

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt update && \
    apt install -y build-essential ca-certificates curl git language-pack-en
ENV LC_ALL=en_US.UTF-8

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
ARG PIP_COMMAND="uv pip"

# Keep the uv/pip cache in /openedx/.cache in every stage: build stages mount a shared
# build cache at /openedx/.cache/pip, and without these variables a stage that installs
# packages outside such a mount leaks its package cache into the image layers.
ENV XDG_CACHE_HOME=/openedx/.cache
# uv reuses wheels it built from source regardless of the glibc they were linked
# against, so keep a separate cache per base image: wheels built on a newer Ubuntu
# (e.g. by another Tutor release) fail to import here. Keep in sync with the base
# image above.
ENV UV_CACHE_DIR=$XDG_CACHE_HOME/pip/ubuntu-24.04

# Constrain the build-time setuptools used in the isolated (PEP 517) build
# environments that uv/pip create for source builds; without it the latest
# setuptools is used regardless of the venv pin, which broke builds when
# setuptools 81 removed pkg_resources. Inherited by all stages, and reused as
# the single source of truth for the venv setuptools pin below.
# https://github.com/overhangio/tutor/issues/1350
RUN echo "setuptools==80.9.0" > /etc/openedx-build-constraints.txt
ENV UV_BUILD_CONSTRAINT=/etc/openedx-build-constraints.txt
ENV PIP_CONSTRAINT=/etc/openedx-build-constraints.txt
# pip 26 no longer applies PIP_CONSTRAINT to build dependencies
ENV PIP_BUILD_CONSTRAINT=/etc/openedx-build-constraints.txt

{{ patch("openedx-dockerfile-minimal") }}

###### Install python in /opt/python and create virtualenv in /openedx/venv
FROM minimal AS python
# Download a prebuilt, standalone CPython with uv instead of compiling it from source
# https://docs.astral.sh/uv/concepts/python-versions/
# https://www.python.org/downloads/
ARG PYTHON_VERSION=3.12.16
ENV UV_PYTHON_INSTALL_DIR=/opt/python
ENV UV_PYTHON_PREFERENCE=only-managed
RUN uv python install $PYTHON_VERSION

# Create virtualenv. The interpreter's own venv module installs pip from the
# bundled ensurepip wheel, without any network access.
RUN "$(uv python find $PYTHON_VERSION)" -m venv /openedx/venv

###### Checkout edx-platform code
FROM minimal AS code
ARG EDX_PLATFORM_REPOSITORY={{ EDX_PLATFORM_REPOSITORY }}
ARG EDX_PLATFORM_VERSION={{ EDX_PLATFORM_VERSION }}
RUN mkdir -p /openedx/edx-platform
WORKDIR /openedx/edx-platform
ADD --keep-git-dir=true $EDX_PLATFORM_REPOSITORY#$EDX_PLATFORM_VERSION .

# Identify tutor user to apply patches using git
RUN git config --global user.email "tutor@overhang.io" \
  && git config --global user.name "Tutor"

{%- if patch("openedx-dockerfile-git-patches-default") %}
# Custom edx-platform patches
{{ patch("openedx-dockerfile-git-patches-default") }}
{%- elif TUTOR_BRANCH_IS_MAIN %}
# Patches in Main node
{%- else %}
# Patches in non-Main mode (i.e., Release mode)

{%- endif %}

{# Add new patches like this: #}
{# RUN curl -fsSL https://github.com/openedx/edx-platform/commit/<GITSHA1>.patch | git am #}
{# Include a comment on why the patch is neccessary. #}

{{ patch("openedx-dockerfile-post-git-checkout") }}

##### Empty layer with just the repo at the root.
# This is useful when overriding the build context with a host repo:
# docker build --build-context edx-platform=/path/to/edx-platform
FROM scratch AS edx-platform
COPY --from=code /openedx/edx-platform /

{# Create empty layers for all bind-mounted directories #}
{% for name in iter_mounted_directories(MOUNTS, "openedx") %}
FROM scratch AS mnt-{{ name }}
{% endfor %}

###### Install python requirements in virtualenv
FROM python AS python-requirements
ENV PATH=/openedx/venv/bin:${PATH}
ENV VIRTUAL_ENV=/openedx/venv/

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt update \
    && apt install -y software-properties-common libmysqlclient-dev libxmlsec1-dev libgeos-dev pkg-config \
     # Install xmlsec dependencies
    libxml2-dev \
    libxmlsec1-openssl

# Install the right version of pip/setuptools. setuptools is left unpinned and
# resolved from the build-constraints file above, so its version lives in one place.
RUN --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    $PIP_COMMAND install -c /etc/openedx-build-constraints.txt \
    # https://pypi.org/project/setuptools/
    # https://pypi.org/project/pip/
    # https://pypi.org/project/wheel/
    setuptools pip==26.2.2 wheel==0.43.0

# Install base requirements and asset-building requirements
RUN --mount=type=bind,from=edx-platform,source=/pyproject.toml,target=/openedx/edx-platform/pyproject.toml \
    --mount=type=bind,from=edx-platform,source=/uv.lock,target=/openedx/edx-platform/uv.lock \
    --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    cd /openedx/edx-platform && uv sync --frozen --no-default-groups --group bundled --group assets --no-install-project --active

# Upgrade certifi until edx-platform pins a version without the compromised emSign roots
# https://emudhra.we-have-a-problem.com/
RUN --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    $PIP_COMMAND install "certifi>=2026.10.19"

# Install extra requirements
RUN --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    $PIP_COMMAND install \
    # Use redis as a django cache https://pypi.org/project/django-redis/
    django-redis==5.4.0

# granian server https://pypi.org/project/granian/
RUN --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    $PIP_COMMAND install --no-cache-dir --compile granian==2.7.4

# Install scorm xblock
RUN $PIP_COMMAND install "openedx-scorm-xblock>=19.0.0,<20.0.0"

{{ patch("openedx-dockerfile-post-python-requirements") }}

{% for extra_requirements in OPENEDX_EXTRA_PIP_REQUIREMENTS %}
RUN --mount=type=cache,target=/openedx/.cache/pip,sharing=shared \
    $PIP_COMMAND install '{{ extra_requirements }}'
{% endfor %}

###### Install nodejs with nodeenv in /openedx/nodeenv
FROM python AS nodejs-requirements
ENV VIRTUAL_ENV=/openedx/venv/
ENV PATH=/openedx/nodeenv/bin:/openedx/venv/bin:${PATH}

# Install nodeenv with the version provided by edx-platform
# https://github.com/openedx/edx-platform/blob/master/requirements/edx/assets.txt
RUN $PIP_COMMAND install nodeenv==1.9.1
# --clean-src drops the extracted Node tarball from /openedx/nodeenv/src (~200MB): it
# is not needed at runtime and duplicates every CVE finding in Node's bundled npm.
RUN nodeenv /openedx/nodeenv --node=24.22.3 --prebuilt --clean-src
# Node bundles an npm whose vendored dependencies (undici, brace-expansion) carry known
# vulnerabilities; upgrade npm itself to a release that ships the fixed versions.
ARG NPM_REGISTRY={{ NPM_REGISTRY }}
RUN --mount=type=cache,target=/root/.npm,sharing=shared \
    npm install -g npm@11.21.2 --registry=$NPM_REGISTRY

# Install nodejs requirements
WORKDIR /openedx/edx-platform
RUN --mount=type=bind,from=edx-platform,source=/package.json,target=/openedx/edx-platform/package.json \
    --mount=type=bind,from=edx-platform,source=/package-lock.json,target=/openedx/edx-platform/package-lock.json \
    --mount=type=bind,from=edx-platform,source=/scripts/copy-node-modules.sh,target=/openedx/edx-platform/scripts/copy-node-modules.sh \
    --mount=type=cache,target=/root/.npm,sharing=shared \
    npm clean-install --no-audit --registry=$NPM_REGISTRY

###### Prepare code, translations and Node.js for building assets. This is shared by the
###### production assets below and by the development image, which builds its own assets.
FROM python-requirements AS pre-assets

# gettext provides msgfmt (compile_xblock_translations / compilemessages).
# rdfind de-duplicates /openedx/staticfiles after collectstatic.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt update && apt install -y gettext rdfind

# Create the "app" user, which plugins may refer to in the openedx-dockerfile-pre-assets
# patch. Commands in this stage run as root. The user id does not matter, because files
# are chowned when they are copied to the production and development stages.
RUN useradd --no-log-init --home-dir /openedx --no-create-home --shell /bin/bash app

ENV PATH=/openedx/venv/bin:./node_modules/.bin:/openedx/nodeenv/bin:${PATH}
ENV VIRTUAL_ENV=/openedx/venv/
ENV COMPREHENSIVE_THEME_DIRS=/openedx/themes
ENV STATIC_ROOT_LMS=/openedx/staticfiles
ENV STATIC_ROOT_CMS=/openedx/staticfiles/studio
# edx-platform runs its scripts (e.g. compile-sass) with "uv run", which first syncs the
# virtualenv to uv.lock. That would silently revert editable installs of mounted packages
# and any other package that we install at a version that differs from the lock.
ENV UV_NO_SYNC=1

COPY --link --from=edx-platform / /openedx/edx-platform
COPY --link --from=nodejs-requirements /openedx/nodeenv /openedx/nodeenv
COPY --link --from=nodejs-requirements /openedx/edx-platform/node_modules /openedx/edx-platform/node_modules

WORKDIR /openedx/edx-platform

{# Install auto-mounted directories as Python packages. #}
{% for name in iter_mounted_directories(MOUNTS, "openedx") %}
COPY --link --from=mnt-{{ name }} / /mnt/{{ name }}
RUN $PIP_COMMAND install -e "/mnt/{{ name }}"
{% endfor %}

# We install edx-platform here because it creates an egg-info folder in the current
# repo. We need both the source code and the virtualenv to run this command.
RUN $PIP_COMMAND install -e .

# Create folder that will store lms/cms.env.yml files, as well as
# the tutor-specific settings files.
RUN mkdir -p /openedx/config ./lms/envs/tutor ./cms/envs/tutor
COPY revisions.yml /openedx/config/
ENV LMS_CFG=/openedx/config/lms.env.yml
ENV CMS_CFG=/openedx/config/cms.env.yml
ENV REVISION_CFG=/openedx/config/revisions.yml
COPY settings/lms/*.py ./lms/envs/tutor/
COPY settings/cms/*.py ./cms/envs/tutor/

# Pull latest translations via atlas
RUN make clean_translations
RUN ./manage.py lms --settings=tutor.i18n pull_plugin_translations --verbose --repository='{{ ATLAS_REPOSITORY }}' --revision='{{ ATLAS_REVISION }}' {{ ATLAS_OPTIONS }}
RUN ./manage.py lms --settings=tutor.i18n pull_xblock_translations --repository='{{ ATLAS_REPOSITORY }}' --revision='{{ ATLAS_REVISION }}' {{ ATLAS_OPTIONS }}
RUN atlas pull --repository='{{ ATLAS_REPOSITORY }}' --revision='{{ ATLAS_REVISION }}' {{ ATLAS_OPTIONS }} \
    translations/edx-platform/conf/locale:conf/locale \
    translations/studio-frontend/src/i18n/messages:conf/plugins-locale/studio-frontend
RUN ./manage.py lms --settings=tutor.i18n compile_xblock_translations
RUN ./manage.py cms --settings=tutor.i18n compile_xblock_translations
RUN ./manage.py lms --settings=tutor.i18n compile_plugin_translations
RUN ./manage.py lms --settings=tutor.i18n compilemessages -v1
RUN ./manage.py lms --settings=tutor.i18n compilejsi18n
RUN ./manage.py cms --settings=tutor.i18n compilejsi18n

{{ patch("openedx-dockerfile-pre-assets") }}

USER root

RUN npm run postinstall  # Postinstall artifacts are stuck in nodejs-requirements layer. Create them here too.

###### Build production assets (webpack, sass, collectstatic) in a dedicated stage so that
###### node/nodeenv and node_modules do not leak into the production image.
FROM pre-assets AS assets

# Build & collect production assets. By default, only assets from the default theme
# will be processed. This makes the docker image lighter and faster to build.
RUN npm run compile-sass -- --skip-themes
RUN npm run webpack

# Now that the default theme is built, build any custom themes
COPY ./themes/ /openedx/themes
RUN npm run compile-sass -- --skip-default

# and finally, collect assets for the production image,
# de-duping assets with symlinks.
RUN ./manage.py lms collectstatic --noinput --settings=tutor.assets && \
    ./manage.py cms collectstatic --noinput --settings=tutor.assets && \
    # De-duplicate static assets with symlinks \
    rdfind -makesymlinks true -followsymlinks true /openedx/staticfiles/

# Drop Node.js and its dependencies, which are only required to build assets. The empty
# node_modules/@edx directory avoids a warning, as it is part of STATICFILES_DIRS.
RUN rm -rf /openedx/nodeenv /openedx/edx-platform/node_modules \
    && mkdir -p /openedx/edx-platform/node_modules/@edx

###### Runtime base of the production and development images, without edx-platform
FROM minimal AS app

# Install system requirements
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt update \
    && apt install -y gettext gfortran graphviz graphviz-dev libffi-dev libfreetype6-dev libgeos-dev libjpeg8-dev liblapack-dev libmysqlclient-dev libpng-dev libsqlite3-dev libxmlsec1-dev lynx mysql-client pkg-config rdfind tzdata

# From then on, run as unprivileged "app" user
# Note that this must always be different from root (APP_USER_ID=0)
ARG APP_USER_ID=1000
RUN if [ "$APP_USER_ID" = 0 ]; then echo "app user may not be root" && false; fi
RUN useradd --no-log-init --home-dir /openedx --create-home --shell /bin/bash --uid ${APP_USER_ID} app
USER ${APP_USER_ID}

# Node.js paths are only populated in the development image
ENV PATH=/openedx/venv/bin:./node_modules/.bin:/openedx/nodeenv/bin:${PATH}
ENV VIRTUAL_ENV=/openedx/venv/
ENV COMPREHENSIVE_THEME_DIRS=/openedx/themes
ENV STATIC_ROOT_LMS=/openedx/staticfiles
ENV STATIC_ROOT_CMS=/openedx/staticfiles/studio
ENV LMS_CFG=/openedx/config/lms.env.yml
ENV CMS_CFG=/openedx/config/cms.env.yml
ENV REVISION_CFG=/openedx/config/revisions.yml

WORKDIR /openedx/edx-platform

# From this stage on (app, production, development, and plugin patches) package installs run
# without a cache mount, so disable the uv/pip download caches: with them enabled, every
# install would leak its cache into an image layer. The build stages above keep theirs.
ENV UV_NO_CACHE=1
ENV PIP_NO_CACHE_DIR=1
# Same as in the pre-assets stage: keep "uv run" from reverting packages in running
# containers (e.g. watchthemes) and in the development image.
ENV UV_NO_SYNC=1

# Copy scripts
COPY --chown=app:app ./bin /openedx/bin
RUN chmod a+x /openedx/bin/*
ENV PATH=/openedx/bin:${PATH}

# Pre-create the user's cache dir so that later BuildKit cache mounts
# (e.g. the dev stage's uv mount) do not leave the parent root-owned.
RUN mkdir -p /openedx/.cache

# Create a data directory, which might be used (or not)
RUN mkdir /openedx/data

# Create the media directory: granian refuses to start if a static path mount does not exist
RUN mkdir /openedx/media

# Create the static assets directory, which is only populated in the production image
RUN mkdir /openedx/staticfiles

# If this "canary" file is missing from a container, then that indicates that a
# local edx-platform was bind-mounted into that container, thus overwriting the
# canary. This information is useful during edx-platform initialisation.
RUN echo \
  "This copy of edx-platform was built into a Docker image." \
  > bindmount-canary

# service variant is "lms" or "cms"
ENV SERVICE_VARIANT=lms
ENV DJANGO_SETTINGS_MODULE=lms.envs.tutor.production

EXPOSE 8000

###### Production image with edx-platform, python requirements and production assets
FROM app AS production

# Note:
# For directories from other stages, we prefer 'COPY --link' to plain 'COPY' because it copies
# without regard to files from previous layers, providing significant caching benefits. However,
# since Linux's username->userid mapping is stored in a file (/etc/passwd), it means that we must
# --chown with an integer user id ($APP_USER_ID) rather the a username (app).

COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=python /opt/python /opt/python
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=assets /openedx/venv /openedx/venv
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=assets /openedx/edx-platform /openedx/edx-platform
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=assets /openedx/staticfiles /openedx/staticfiles
# Other files, such as the ones that plugins add in the openedx-dockerfile-pre-assets patch
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --exclude=venv --exclude=edx-platform --exclude=staticfiles --exclude=.cache --from=assets /openedx /openedx
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=assets /mnt /mnt

{{ patch("openedx-dockerfile") }}

###### Development image with dev/test dependencies
# This does not inherit from production, to avoid building production assets for nothing.
FROM app AS development

COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=python /opt/python /opt/python
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=pre-assets /openedx/venv /openedx/venv
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --exclude=node_modules --from=pre-assets /openedx/edx-platform /openedx/edx-platform
# Other files, such as the ones that plugins add in the openedx-dockerfile-pre-assets patch
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --exclude=venv --exclude=edx-platform --exclude=staticfiles --exclude=nodeenv --exclude=.cache --from=pre-assets /openedx /openedx
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=pre-assets /mnt /mnt
COPY --chown=app:app ./themes/ /openedx/themes

{{ patch("openedx-dockerfile") }}

# Install useful system requirements (as root)
USER root
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt update && \
    apt install -y vim iputils-ping dnsutils telnet
USER app

# Restore Node for dev-time asset work (`npm run build-dev`, theme editing).
# Production image intentionally omits Node; see issue #1552.
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=nodejs-requirements /openedx/nodeenv /openedx/nodeenv
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=nodejs-requirements /openedx/edx-platform/node_modules /openedx/node_modules
# Symlink node_modules such that we can bind-mount the edx-platform repository
RUN ln -s /openedx/node_modules /openedx/edx-platform/node_modules

# Install dev python requirements
RUN uv export --frozen --no-hashes --no-default-groups --group development | \
    $PIP_COMMAND install -r /dev/stdin
# The development dependency group pins the old certifi again, so upgrade it one more time
RUN $PIP_COMMAND install "certifi>=2026.10.19"
# https://pypi.org/project/ipdb/
# https://pypi.org/project/ipython (>=Python 3.10 started with 8.20)
RUN $PIP_COMMAND install ipdb==0.13.13 ipython==8.24.0

{# Re-install mounted requirements, otherwise they will be superseded by upstream reqs #}
{% for name in iter_mounted_directories(MOUNTS, "openedx") %}
COPY --link --chown=$APP_USER_ID:$APP_USER_ID --from=mnt-{{ name }} / /mnt/{{ name }}
RUN $PIP_COMMAND install -e "/mnt/{{ name }}"
{% endfor %}

# Add ipdb as default PYTHONBREAKPOINT
ENV PYTHONBREAKPOINT=ipdb.set_trace

# Point unit tests at the MongoDB container
ENV EDXAPP_TEST_MONGO_HOST={{ MONGODB_HOST }}
ENV EDXAPP_TEST_MONGO_PORT_NUM={{ MONGODB_PORT }}

# Compile static assets: in development mode all static assets are stored in edx-platform,
# and the location of these files is stored in webpack-stats.json.
RUN npm run build-dev

{{ patch("openedx-dev-dockerfile-post-python-requirements") }}

# Default django settings
ENV DJANGO_SETTINGS_MODULE=lms.envs.tutor.development

CMD ["./manage.py", "$SERVICE_VARIANT", "runserver", "0.0.0.0:8000"]

###### Final image with production cmd
FROM production AS final

# Default amount of Granian worker processes
ENV GRANIAN_WORKERS=2

# Copy granian configuration file
COPY --chown=app:app settings/granian-config /openedx

# Run server: granian has no config file support, so run-granian converts /openedx/granian-config to CLI arguments
CMD ["run-granian"]

{{ patch("openedx-dockerfile-final") }}

