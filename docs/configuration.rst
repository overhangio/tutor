.. _configuration_customisation:

Configuration and customisation
===============================

Tutor offers plenty of possibilities for platform customisation out of the box. There are two main ways in which the base Open edX installation can be customised:

a. Modifying the Tutor :ref:`configuration parameters <configuration>`.
b. Modifying the :ref:`Open edX docker image <custom_openedx_docker_image>` that runs the Open edX platform.

This section does not cover :ref:`plugin development <plugin_development>`. For simple changes, such as modifying the ``*.env.yml`` files or the edx-platform settings, *you should not fork edx-platform or tutor*! Instead, you should create a simple :ref:`plugin for Tutor <plugin_development_tutorial>`.

.. _configuration:

Configuration
-------------

With Tutor, all Open edX deployment parameters are stored in a single ``config.yml`` file. This is the file that is generated when you run ``tutor local launch`` or ``tutor config save``. To view the content of this file, run::

    cat "$(tutor config printroot)/config.yml"

By default, this file contains only the required configuration parameters for running the platform. Optional configuration parameters may also be specified to modify the default behaviour. To do so, you can edit the ``config.yml`` file manually::

    vim "$(tutor config printroot)/config.yml"

Tutor edits this file in place, so the comments, the blank lines and the order of the entries that you write there are all preserved. Entries that hold a Jinja expression are preserved as well, and re-evaluated every time the configuration is loaded::

    CMS_HOST: "studio.{{ LMS_HOST }}"

The exception is an expression that produces a different result every time, such as ``"{{ 24|random_string }}"``: those are replaced by one of their results, so that generated passwords and secret keys do not change behind your back.

Note that the spelling of booleans is not preserved: a hand-written ``yes``, ``no``, ``on`` or ``off`` keeps its meaning, but it is written back as ``true`` or ``false`` whenever the file is saved for another reason.

Alternatively, you can set each parameter from the command line::

    tutor config save --set PARAM1=VALUE1 --set PARAM2=VALUE2

Values set this way are always written as literals: use them to store a result, and edit ``config.yml`` by hand to store an expression. The same goes for the answers to ``tutor config save --interactive`` and ``tutor local launch``, unless you accept the current value.

Or from the system environment::

    export TUTOR_PARAM1=VALUE1

Once the base configuration is created or updated, the environment is automatically re-generated. The environment is the set of all files required to manage an Open edX platform: Dockerfile, ``lms.env.yml``, settings files, etc. You can view the environment files in the ``env`` folder::

    ls "$(tutor config printroot)/env"

With an up-to-date environment, Tutor is ready to launch an Open edX platform and perform usual operations. Below, we document some of the configuration parameters.

Individual service activation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``RUN_MEILISEARCH`` (default: ``true``)
- ``RUN_MONGODB`` (default: ``true``)
- ``RUN_MYSQL`` (default: ``true``)
- ``RUN_REDIS`` (default: ``true``)
- ``RUN_SMTP`` (default: ``true``)
- ``ENABLE_HTTPS`` (default: ``false``)

Every single Open edX service may be (de)activated at will by these configuration parameters. This is useful if you want, for instance, to distribute the various Open edX services on different servers.

Docker
~~~~~~

.. _docker_images:

Custom images
*************

- ``DOCKER_IMAGE_OPENEDX`` (default: ``"{{ DOCKER_REGISTRY }}overhangio/openedx:{{ TUTOR_VERSION }}"``)

This configuration parameter defines the name of the Docker image to run for the lms and cms containers. By default, the Docker image tag matches the Tutor version it was built with.

- ``DOCKER_IMAGE_OPENEDX_DEV`` (default: ``"openedx-dev:{{ TUTOR_VERSION }}"``)

This configuration parameter defines the name of the Docker image to run the development version of the lms and cms containers.  By default, the Docker image tag matches the Tutor version it was built with.

.. https://hub.docker.com/r/devture/exim-relay/tags

- ``DOCKER_IMAGE_CADDY`` (default: ``"docker.io/caddy:2.11.7"``)

This configuration parameter defines which Caddy Docker image to use.

- ``DOCKER_IMAGE_MEILISEARCH`` (default: ``"docker.io/getmeili/meilisearch:v1.36.0"``)

This configuration parameter defines which Meilisearch Docker image to use.

- ``DOCKER_IMAGE_MONGODB`` (default: ``"docker.io/mongo:7.0.50"``)

This configuration parameter defines which MongoDB Docker image to use.

.. https://hub.docker.com/_/mysql/tags?page=1&name=8.0

- ``DOCKER_IMAGE_MYSQL`` (default: ``"docker.io/mysql:8.4.11"``)

This configuration parameter defines which MySQL Docker image to use.

.. https://hub.docker.com/_/redis/tags

- ``DOCKER_IMAGE_REDIS`` (default: ``"docker.io/redis:7.4.10"``)

This configuration parameter defines which Redis Docker image to use.

.. https://hub.docker.com/r/devture/exim-relay/tags

- ``DOCKER_IMAGE_SMTP`` (default: ``"docker.io/devture/exim-relay:4.96-r1-0``)

This configuration parameter defines which Simple Mail Transfer Protocol (SMTP) Docker image to use.

- ``DOCKER_IMAGE_PERMISSIONS`` (default: ``"{{ DOCKER_REGISTRY }}overhangio/openedx-permissions:{{ TUTOR_VERSION }}"``)

This configuration parameter defines the Docker image to be used for setting file permissions. The default image sets all containers to be run as unprivileged users.

Custom registry
***************

- ``DOCKER_REGISTRY`` (default: ``"docker.io/"``)

You may want to pull/push images from/to a custom docker registry. For instance, for a registry running on ``localhost:5000``, define::

    DOCKER_REGISTRY: localhost:5000/

(the trailing ``/`` is important)

.. _openedx_configuration:

Compose
*******

- ``DEV_PROJECT_NAME`` (default: ``"{{ TUTOR_APP }}_dev"``)

This configuration parameter sets the Development version of the Docker Compose project name.

- ``LOCAL_PROJECT_NAME`` (default: ``"{{ TUTOR_APP }}_local"``)

This configuration parameter sets the Local version of the Docker Compose project name.

Open edX customisation
~~~~~~~~~~~~~~~~~~~~~~

- ``EDX_PLATFORM_REPOSITORY`` (default: ``"https://github.com/openedx/edx-platform.git"``)

This defines the git repository from which you install Open edX platform code. If you run an Open edX fork with custom patches, set this to your own git repository. You may also override this configuration parameter at build time, by providing a ``--build-arg`` option.

- ``OPENEDX_COMMON_VERSION`` (default: ``"release/verawood.2"``, or ``master`` in :ref:`Tutor Main <main>`)

This defines the default version that will be pulled from all Open edX git repositories.

- ``EDX_PLATFORM_VERSION`` (default: the value of ``OPENEDX_COMMON_VERSION``)

This defines the version that will be pulled from just the Open edX platform git repositories. You may also override this configuration parameter at build time, by providing a ``--build-arg`` option.

- ``OPENEDX_CMS_GRANIAN_WORKERS`` (default: ``2``)
- ``OPENEDX_LMS_GRANIAN_WORKERS`` (default: ``2``)

By default, there are 2 Granian worker processes to serve requests for the LMS and the CMS. You should reduce this value to 1 if your computer/server does not have enough memory. You can increase it when you need higher throughput, as long as CPU and memory resources are available.

- ``OPENEDX_INIT_REINDEX_COURSES`` (default: ``true``)

When enabled, ``tutor local/k8s/dev launch`` and ``do init`` rebuild the courseware search index of all active courses with ``./manage.py cms reindex_course --active``. This step runs synchronously and can take a long time on instances with many courses. Set it to ``false`` to skip it; note that on-publish indexing only covers recently edited content, so you should then reindex courses on a schedule (see ``OPENEDX_REINDEX_COURSES_SCHEDULE`` below) or manually after importing courses, restoring Meilisearch data or upgrading from Ulmo, which discards the Meilisearch index::

    tutor local run cms ./manage.py cms reindex_course --active

- ``OPENEDX_REINDEX_COURSES_SCHEDULE`` (default: ``""``)

A `cron schedule expression <https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/#schedule-syntax>`__, such as ``"0 1 * * *"`` for every day at 01:00 in the timezone of the Kubernetes control plane (usually UTC). When set, ``tutor k8s start`` creates a ``cms-reindex-courses`` Kubernetes CronJob that runs ``./manage.py cms reindex_course --active`` on that schedule. Combine it with ``OPENEDX_INIT_REINDEX_COURSES: false`` to move course reindexing out of ``tutor k8s launch``. When you unset it later, run ``tutor k8s stop`` (or ``kubectl delete cronjob cms-reindex-courses``) to remove the existing CronJob. The CronJob has its own pod spec: customizations that you apply to the ``cms-job`` Job, such as a private image registry or extra environment variables, must also be applied to the ``cms-reindex-courses`` CronJob, e.g. with the :patch:`k8s-override` patch. With ``tutor local``, which has no scheduler, add an equivalent entry to the host crontab instead. Use absolute paths, since cron runs with a minimal ``PATH``::

    0 1 * * * /path/to/tutor local run cms ./manage.py cms reindex_course --active

- ``OPENEDX_CELERY_REDIS_DB`` (default: ``0``)
- ``OPENEDX_CACHE_REDIS_DB`` (default: ``1``)

These two configuration parameters define which Redis database to use for Open edX cache and celery task.

.. _openedx_extra_pip_requirements:

- ``OPENEDX_EXTRA_PIP_REQUIREMENTS`` (default: ``[]``)

Define extra pip packages that are going to be installed for edx-platform.

- ``NPM_REGISTRY`` (default: ``"https://registry.npmjs.org/"``)

This defines the registry from which you'll be pulling NPM packages when building Docker images. Like ``EDX_PLATFORM_REPOSITORY``, this can be overridden at build time with a ``--build-arg`` option.

- ``OPENEDX_AWS_ACCESS_KEY`` (default: ``""``)

This configuration parameter sets the Django setting ``AWS_ACCESS_KEY_ID`` in edx-platform's LMS, CMS, envs, and production.py for use by the library django-storages with Amazon S3.

- ``OPENEDX_AWS_SECRET_ACCESS_KEY`` (default: ``""``)

This configuration parameter sets the Django setting ``AWS_SECRET_ACCESS_KEY`` in edx-platform's LMS, CMS, envs, and production.py for use by the library django-storages with Amazon S3.

- ``OPENEDX_MYSQL_DATABASE`` (default: ``"openedx"``)

This configuration parameter sets the name of the MySQL Database to be used by the Open edX Instance.

- ``OPENEDX_MYSQL_USERNAME`` (default: ``"openedx"``)

This configuration parameter sets the username associated with the MySQL Database.

CMS OAUTH2 SSO
~~~~~~~~~~~~~~

- ``CMS_OAUTH2_KEY_SSO`` (default: ``"cms-sso"``)

This defines the Studio's (CMS) OAUTH 2.0 Login (Key or Client ID) for SSO in the production environment.

- ``CMS_OAUTH2_KEY_SSO_DEV`` (default: ``"cms-sso-dev"``)

This defines the Studio's (CMS) OAUTH 2.0 Login (Key or Client ID) for SSO in the development environment.

For more information, see `Enabling OAuth for Studio login <https://github.com/openedx/edx-platform/blob/master/docs/guides/studio_oauth.rst>`__.

JWTs
~~~~

- ``JWT_COMMON_AUDIENCE`` (default: ``"openedx"``)
- ``JWT_COMMON_ISSUER`` (default: ``"{% if ENABLE_HTTPS %}https{% else %}http{% endif %}://{{ LMS_HOST }}/oauth2"``)
- ``JWT_COMMON_SECRET_KEY`` (default: ``"{{ OPENEDX_SECRET_KEY }}"``)

These configuration parameters are rendered into the ``JWT_AUTH`` dictionary with keys ``JWT_AUDIENCE``, ``JWT_ISSUER``, and ``JWT_SECRET_KEY``, respectively. These parameters may be changed in order to create a custom user login for testing purposes.

Vendor services
~~~~~~~~~~~~~~~

Caddy
*****

- ``CADDY_HTTP_PORT`` (default: ``80``)
- ``ENABLE_WEB_PROXY`` (default: ``true``)

`Caddy <https://caddyserver.com>`__ is a web server used in Tutor both as a web proxy and for the generation of SSL/TLS certificates at runtime. Port indicated by ``CADDY_HTTP_PORT`` is exposed on the host, in addition to port 443. If ``ENABLE_WEB_PROXY`` is set to ``false`` then we assume that SSL termination does not occur in the Caddy container and only ``CADDY_HTTP_PORT`` is exposed on the host.

MySQL
*****

- ``RUN_MYSQL`` (default: ``true``)
- ``MYSQL_HOST`` (default: ``"mysql"``)
- ``MYSQL_PORT`` (default: ``3306``)
- ``MYSQL_ROOT_USERNAME`` (default: ``"root"``)
- ``MYSQL_ROOT_PASSWORD`` (default: randomly generated) Note that you are responsible for creating the root user if you are using a managed database.

By default, a running Open edX platform deployed with Tutor includes all necessary 3rd-party services, such as MySQL, MongoDb, etc. But it's also possible to store data on a separate database, such as `Amazon RDS <https://aws.amazon.com/rds/>`_. For instance, to store data on an external MySQL database set the following configuration::

    RUN_MYSQL: false
    MYSQL_HOST: yourhost
    MYSQL_ROOT_USERNAME: <root user name>
    MYSQL_ROOT_PASSWORD: <root user password>

.. note::
    When configuring an external MySQL database, please make sure it is using version 8.4.

Meilisearch
***********

.. note::
    Meilisearch is a required component of the Open edX platform. Setting ``RUN_MEILISEARCH: false`` does not disable it: it only tells Tutor that Meilisearch is hosted externally, in which case the settings below must point to that instance.

- ``MEILISEARCH_URL`` (default: ``"http://meilisearch:7700"``): internal URL used for backend-to-backend communication.
- ``MEILISEARCH_PUBLIC_URL`` (default: ``"{% if ENABLE_HTTPS %}https{% else %}http{% endif %}://meilisearch.{{ LMS_HOST }}"``): external URL from which the frontend will access the Meilisearch instance.
- ``MEILISEARCH_INDEX_PREFIX`` (default: ``"tutor_"``)
- ``MEILISEARCH_MASTER_KEY`` (default: ``"{{ 24|random_string }}"``)
- ``MEILISEARCH_API_KEY_UID`` (default: ``"{{ 4|uuid }}"``): UID used to sign the API key.
- ``MEILISEARCH_API_KEY`` (default: ``"{{ MEILISEARCH_MASTER_KEY|uid_master_hash(MEILISEARCH_API_KEY_UID) }}"``)

To reset the Meilisearch API key, make sure to unset both the API key and it's UID:

    tutor config save --unset MEILISEARCH_API_KEY_UID MEILISEARCH_API_KEY

MongoDB
*******

- ``RUN_MONGODB`` (default: ``true``)
- ``MONGODB_DATABASE`` (default: ``"openedx"``)
- ``MONGODB_HOST`` (default: ``"mongodb"``): accepts a comma-separated list of hosts for replica set configs.
- ``MONGODB_PASSWORD`` (default: ``"{{ MONGODB_INTERNAL_PASSWORD }}"`` when ``RUN_MONGODB`` is true, ``""`` otherwise)
- ``MONGODB_PORT`` (default: ``27017``)
- ``MONGODB_USERNAME`` (default: ``"openedx"`` when ``RUN_MONGODB`` is true and ``MONGODB_PASSWORD`` is not empty, ``""`` otherwise)
- ``MONGODB_INTERNAL_PASSWORD`` (default: randomly generated): password of the MongoDB instance run by Tutor.
- ``MONGODB_USE_SSL`` (default: ``false``)
- ``MONGODB_REPLICA_SET`` (default: ``""``)
- ``MONGODB_AUTH_MECHANISM`` (default: ``""``)
- ``MONGODB_AUTH_SOURCE`` (default: ``"admin"``)

The MongoDB instance run by Tutor requires authentication. Each time it starts, the ``MONGODB_USERNAME`` user is created in the ``admin`` database with the ``root`` role, or its password is reset to ``MONGODB_PASSWORD``. Its roles are only set on creation, so you can restrict them afterwards. Plugins that connect to MongoDB must use ``MONGODB_USERNAME``, ``MONGODB_PASSWORD`` and ``MONGODB_AUTH_SOURCE``. Commands that you run in the MongoDB container, such as ``mongosh`` or ``mongodump``, need the ``--username``, ``--password`` and ``--authenticationDatabase=admin`` options: the credentials are available there as the ``MONGODB_USERNAME`` and ``MONGODB_PASSWORD`` environment variables.

To disable authentication, for instance to run MongoDB images older than 6.0, set ``MONGODB_PASSWORD`` to ``""``.

Custom ``command`` (Docker Compose) or ``args`` (Kubernetes) of the ``mongodb`` service are passed as extra options to ``mongod``, which must not include ``--auth``, ``--bind_ip``, ``--port``, ``--fork``, ``--logpath`` or ``--replSet``. If you change ``MONGODB_USERNAME``, the previous user is not removed.

Note that most of these settings will have to be modified to connect to a MongoDB cluster that runs separately of Tutor, such as `Atlas <https://www.mongodb.com/atlas>`__. In particular, the authentication source, mechanism and the SSL connection parameters should not be specified as part of the `host URI <https://www.mongodb.com/docs/manual/reference/connection-string/>`__ but as separate Tutor settings. Supported values for ``MONGODB_AUTH_MECHANISM`` are the same as for pymongo (see the `pymongo documentation <https://pymongo.readthedocs.io/en/stable/examples/authentication.html>`__).

Redis
*****

- ``RUN_REDIS`` (default: ``true``)
- ``REDIS_HOST`` (default: ``"redis"``)
- ``REDIS_PORT`` (default: ``6379``)
- ``REDIS_USERNAME`` (default: ``"default"`` when ``RUN_REDIS`` is true, ``""`` otherwise)
- ``REDIS_PASSWORD`` (default: ``"{{ REDIS_INTERNAL_PASSWORD }}"`` when ``RUN_REDIS`` is true, ``""`` otherwise)
- ``REDIS_INTERNAL_PASSWORD`` (default: randomly generated): password of the Redis instance run by Tutor.

The Redis instance run by Tutor requires a password. To connect to an external Redis server, set ``RUN_REDIS: false`` along with the ``REDIS_USERNAME`` and ``REDIS_PASSWORD`` of that server. Plugins that connect to Redis must include ``REDIS_USERNAME`` and ``REDIS_PASSWORD`` in their connection URLs. The password applies to the ``default`` Redis user: to use a different ``REDIS_USERNAME`` with the Redis instance run by Tutor, declare that user with a ``user`` directive in the ``redis-conf`` patch (see the `Redis ACL documentation <https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/>`__).

Note that Redis has replaced Rabbitmq as the Celery message broker since Tutor v11.0.0.

SMTP
****

- ``RUN_SMTP`` (default: ``true``)
- ``SMTP_HOST`` (default: ``"smtp"``)
- ``SMTP_PORT`` (default: ``8025``)
- ``SMTP_USERNAME`` (default: ``""``)
- ``SMTP_PASSWORD`` (default: ``""``)
- ``SMTP_USE_TLS`` (default: ``false``)
- ``SMTP_USE_SSL`` (default: ``false``)

Note that the SMTP server shipped with Tutor by default does not implement TLS. With external servers, only one of SSL or TLS should be enabled, at most.

SSL/TLS certificates for HTTPS access
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``ENABLE_HTTPS`` (default: ``false``)

When ``ENABLE_HTTPS`` is ``true``, the whole Open edX platform will be reconfigured to work with "https" URIs. Calls to "http" URIs will be redirected to "https". By default, SSL/TLS certificates will automatically be generated by Tutor (thanks to `Caddy <https://caddyserver.com/>`__) from the `Let's Encrypt <https://letsencrypt.org/>`_ certificate authority.

The following DNS records must exist and point to your server::

    LMS_HOST (e.g: myopenedx.com)
    CMS_HOST (e.g: studio.myopenedx.com)
    MEILISEARCH_HOST (e.g: meilisearch.myopenedx.com)

Plugins may add domain names of their own, which must also point to your server: the simplest way to cover all of them is to create a wildcard CNAME record for the subdomains of ``LMS_HOST``, as described in :ref:`dns_records`.

Thus, **this feature will (probably) not work in development** because the DNS records will (probably) not point to your development machine.

Let's Encrypt enforces `rate limits <https://letsencrypt.org/docs/rate-limits/>`__, which are reached sooner as the number of domain names of your platform grows: if certificates are not generated, check the :ref:`troubleshooting section <letsencrypt_rate_limits>`.

If you would like to perform SSL/TLS termination with your own custom certificates, you will have to keep ``ENABLE_HTTPS=true`` and turn off the Caddy load balancing with ``ENABLE_WEB_PROXY=false``. See the corresponding :ref:`tutorial <web_proxy>` for more information.

.. _customise:

Kubernetes
~~~~~~~~~~

- ``K8S_NAMESPACE`` (default: ``"openedx"``)

This configuration parameter sets the Kubernetes Namespace.

Miscellaneous Project Settings
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``CONTACT_EMAIL`` (default: ``"contact@{{ LMS_HOST }}"``)

This configuration parameter sets the Contact Email.

- ``PLATFORM_NAME`` (default: ``"My Open edX"``)

This configuration parameter sets the Platform Name.

.. _custom_openedx_docker_image:

Custom Open edX docker image
----------------------------

There are different ways you can customise your Open edX platform. For instance, optional features can be activated during configuration. But if you want to add unique features to your Open edX platform, you are going to have to modify and re-build the ``openedx`` docker image. This is the image that contains the ``edx-platform`` repository: it is in charge of running the web application for the Open edX "core". Both the LMS and the CMS run from the ``openedx`` docker image.

On a vanilla platform deployed by Tutor, the image that is run is downloaded from the `overhangio/openedx repository on Docker Hub <https://hub.docker.com/r/overhangio/openedx/>`_. This is also the image that is downloaded whenever we run ``tutor images pull openedx``. But you can decide to build the image locally instead of downloading it. To do so, build and tag the ``openedx`` image::

    tutor images build openedx

The following sections describe how to modify various aspects of the docker image. Every time, you will have to re-build your own image with this command. Re-building should take ~20 minutes on a server with good bandwidth. After building a custom image, you should stop the old running containers::

    tutor local stop

The custom image will be used the next time you run ``tutor local launch`` or ``tutor local start``. Do not attempt to run ``tutor local restart``! Restarting will not pick up the new image and will continue to use the old image.

"openedx" Docker image build arguments
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

When building the "openedx" Docker image, it is possible to specify a few `arguments <https://docs.docker.com/engine/reference/builder/#arg>`__:

- ``EDX_PLATFORM_REPOSITORY`` (default: ``"{{ EDX_PLATFORM_REPOSITORY }}"``)
- ``EDX_PLATFORM_VERSION`` (default: ``"{{ EDX_PLATFORM_VERSION }}"``, which if unset defaults to ``{{ OPENEDX_COMMON_VERSION }}``)
- ``NPM_REGISTRY`` (default: ``"{{ NPM_REGISTRY }}"``)

These arguments can be specified from the command line, `very much like Docker <https://docs.docker.com/engine/reference/commandline/build/#set-build-time-variables---build-arg>`__. For instance::

    tutor images build -a EDX_PLATFORM_VERSION=customsha1 openedx

Adding custom themes
~~~~~~~~~~~~~~~~~~~~

See :ref:`the corresponding tutorial <theming>`.

.. _custom_extra_xblocks:

Installing extra xblocks and requirements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Would you like to include custom xblocks, or extra requirements to your Open edX platform? Additional requirements can be added to the ``OPENEDX_EXTRA_PIP_REQUIREMENTS`` parameter in the :ref:`config file <configuration>`. For instance, to include the `polling xblock from Opencraft <https://github.com/open-craft/xblock-poll/>`_::

    tutor config save --append OPENEDX_EXTRA_PIP_REQUIREMENTS=git+https://github.com/open-craft/xblock-poll.git

Then, the ``openedx`` docker image must be rebuilt::

    tutor images build openedx

Then, restart tutor for the changes to take effect::

    tutor local reboot -d

If your extra requirements have database migrations, those need to be run as well. If you are unsure of whether this is required, it is always good to run this command as it is idempotent::

    tutor local do init

.. _edx_platform_fork:

Running a fork of ``edx-platform``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

You may want to run your own flavor of edx-platform instead of the `official version <https://github.com/openedx/edx-platform/>`_. To do so, you will have to re-build the openedx image with the proper environment variables pointing to your repository and version::

    tutor images build openedx \
        --build-arg EDX_PLATFORM_REPOSITORY=https://mygitrepo/edx-platform.git \
        --build-arg EDX_PLATFORM_VERSION=my-tag-or-branch

Note that your edx-platform version must be a fork of the latest release **tag** (and not branch) in order to work. This latest tag can be obtained by running::

    tutor config printvalue OPENEDX_COMMON_VERSION

If you don't create your fork from this tag, you *will* have important compatibility issues with other services. In particular:

- Do not try to run a fork from an older (pre-Verawood) version of edx-platform: this will simply not work.
- Do not try to run a fork from the edx-platform master branch: there is a 99% probability that it will fail.
- Do not try to run a fork from the release/verawood branch: Tutor will attempt to apply security and bug fix patches that might already be included in the release/verawood but which were not yet applied to the latest release tag. Patch application will thus fail if you base your fork from the release/verawood branch.

.. _i18n:

Getting and customizing Translations
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Tutor builds images with the latest translations using the ``atlas pull`` `command <https://github.com/openedx/openedx-atlas>`_.

By default the translations are pulled from the `openedx-translations repository <https://github.com/openedx/openedx-translations>`_
from the ``ATLAS_REVISION`` branch. You can use custom translations on your fork of the openedx-translations repository by setting the following configuration parameters:

- ``ATLAS_REVISION`` (default: ``"main"`` for Tutor Main, or ``"{{ OPENEDX_COMMON_VERSION }}"`` if a named release is used). Note that if you're running on a point release (for example, ``release/verawood.1``), you will not be able to pull any upstream additions to translations - they will be "frozen" at that Git tag. If you're making changes to your language on Transifex, it is recommended to set this value to the Git branch (for example, ``release/verawood``) to pick up any new translations that occur for that release.
- ``ATLAS_REPOSITORY`` (default: ``"openedx/openedx-translations"``). There's a feature request to `support GitLab and other providers <https://github.com/openedx/openedx-atlas/issues/20>`_.
- ``ATLAS_OPTIONS`` (default: ``""``) Pass additional arguments to ``atlas pull``. Refer to the `atlas documentations <https://github.com/openedx/openedx-atlas>`_ for more information.

If you are not running Open edX in English (``LANGUAGE_CODE`` default: ``"en"``), chances are that some strings will not be properly translated. In most cases, this is because not enough contributors have helped translate Open edX into your language. It happens!

With ``atlas``, it's possible to add custom translations by either `contributing to the Translations project in Transifex <https://docs.openedx.org/en/latest/translators/index.html>`_ or forking the `openedx-translations repository <https://github.com/openedx/openedx-translations>`_
and making custom changes as explained in `the repository docs <https://github.com/openedx/openedx-translations#readme>`_.

Once you've applied your changes, you'll need to do the following:

#. Add the .po/.json translation files to the correct locations

#. Run the command ``tutor images build mfe``

#. Restart with ``tutor local restart``

For advanced translation customization — including overriding theme translations and managing
translations for forked repositories, custom plugins, and additional MFEs — see
:ref:`Customizing and Overriding Translations <custom-translations>`.

Running a different ``openedx`` Docker image
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

By default, Tutor runs the `overhangio/openedx <https://hub.docker.com/r/overhangio/openedx/>`_ docker image from Docker Hub. If you have an account on `hub.docker.com <https://hub.docker.com>`_ or you have a private image registry, you can build your image and push it to your registry with::

    tutor config save --set DOCKER_IMAGE_OPENEDX=docker.io/myusername/openedx:mytag
    tutor images build openedx
    tutor images push openedx

(See the relevant :ref:`configuration parameters <docker_images>`.)

The customised Docker image tag value will then be used by Tutor to run the platform, for instance when running ``tutor local launch``.


Passing custom docker build options
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

You can set a limited set of Docker build options via ``tutor images build`` command. In some situations it might be necessary to tweak the docker build command, ex- setting up build caching using buildkit.
In these situations, you can set ``--docker-arg`` flag in the ``tutor images build`` command. You can set any `supported options <https://docs.docker.com/engine/reference/commandline/build/#options>`_ in the docker build command, For example::

    tutor images build openedx \
        --build-arg BUILDKIT_INLINE_CACHE=1 \
        --docker-arg="--cache-from" \
        --docker-arg="docker.io/myusername/openedx:mytag"

This will result in passing the ``--cache-from`` option with the value ``docker.io/myusername/openedx:mytag`` to the docker build command.


Modifying ``edx-platform`` settings
-----------------------------------

The default settings module loaded by ``edx-platform`` is ``tutor.production`` in production and ``tutor.development`` in development. The folders ``$(tutor config printroot)/env/apps/openedx/settings/lms`` and ``$(tutor config printroot)/env/apps/openedx/settings/cms`` are mounted as ``edx-platform/lms/envs/tutor`` and ``edx-platform/cms/envs/tutor`` inside the docker containers. To modify these settings you must create a plugin that implements one or more of the patch statements in those setting files. See the :ref:`plugin_development_tutorial` tutorial for more information on how to create a plugin.


.. _theming:

Installing a custom theme
-------------------------

Comprehensive theming is enabled by default, but only the default theme is compiled. `Indigo <https://github.com/overhangio/indigo>`__ is a better, ready-to-run theme that you can start using today.

To compile your own theme, add it to the ``env/build/openedx/themes/`` folder::

    git clone https://github.com/me/myopenedxtheme.git \
      "$(tutor config printroot)/env/build/openedx/themes/myopenedxtheme"

The ``themes`` folder should have the following structure::

    openedx/themes/
        mycustomtheme1/
            cms/
                ...
            lms/
                ...
        mycustomtheme2/
            ...

Then you must rebuild the openedx Docker image::

    tutor images build openedx

Then you should enable your theme with the :ref:`settheme command <settheme>`. Finally, by restarting the services, you'll be able to see your theme::

    tutor local restart

.. note::
    To modify or develop a new theme from scratch, see :ref:`Open edX theme development <theme_development>`.


Using Google Mail as an SMTP server
-----------------------------------

By default, Tutor comes with a simple SMTP server for sending emails. Such a server has an important limitation: it does not implement mailing good practices, such as DKIM or SPF. As a consequence. the emails you send might be flagged as spam by their recipients. Thus, you might want to disable the SMTP server and run your own, for instance using your Google Mail account.

.. warning::
  Google Mail SMTP servers come with their own set of limitations. For instance, you are limited to sending 500 emails a day. Reference: https://support.google.com/mail/answer/22839

Authorization for Third-Party Access :

To enhance security, Google recommends the use of "Application-Specific Passwords" for third-party access to Google services. It's crucial to follow these steps to enable this feature:

1. Activate 2-Step Verification for the Google Account. This is essential for setting up application-specific passwords.
2. Visit the Google Account Security page.
3. Under 'Signing in to Google,' select 'App passwords.'
4. It may be necessary to sign in again. After signing in, choose "Select app" and select "Other (Custom name)" from the dropdown menu.
5. Enter a name that describes the purpose of this password, such as 'Tutor SMTP'.
6. Click 'Generate' to receive your 16-character app-specific password. Make sure to record this password securely.

Reference: https://support.google.com/mail/answer/185833

Then, check that you can reach the Google Mail SMTP service from your own server::

    $ telnet smtp.gmail.com 587

If you get ``Connected to smtp.gmail.com.`` then it means that you can successfully reach the Google Mail SMTP servers. If not, you will have to reconfigure your firewall.

To exit the ``telnet`` shell, type ``ctrl+]``, then ``ctrl+d``.

Then, disable the SMTP server that comes with Tutor::

    $ tutor config save --set RUN_SMTP=false

Configure credentials to access your SMTP server::

    $ tutor config save \
      --set SMTP_HOST=smtp.gmail.com \
      --set SMTP_PORT=587 \
      --set SMTP_USE_SSL=false  \
      --set SMTP_USE_TLS=true \
      --set SMTP_USERNAME=YOURUSERNAME@gmail.com \
      --set SMTP_PASSWORD='YOURPASSWORD'

Don't forget to replace your email address and password in the prompt above. If your email password contains special characters, you might have to escape them.

Then, restart your platform::

    $ tutor local launch

That's it! You can send a test email with the following command::

    $ tutor local run --no-deps lms ./manage.py lms shell -c \
      "from django.core.mail import send_mail; send_mail('test subject', 'test message', 'YOURUSERNAME@gmail.com', ['YOURRECIPIENT@domain.com'])"
