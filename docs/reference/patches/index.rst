.. _patches:

======================
Template patch catalog
======================

This is the list of all patches used across Tutor (outside of any plugin). To learn what patches are and how to use them in your plugins, check :ref:`template_patches`. Alternatively, you can search for patches in Tutor templates by grepping the source code::

    git clone https://github.com/overhangio/tutor
    cd tutor
    git grep "{{ patch" -- tutor/templates

Or you can list all available patches with the following command::

    tutor config patches list

See also `this GitHub search <https://github.com/search?utf8=✓&q={{+patch+repo%3Aoverhangio%2Ftutor+path%3Atutor%2Ftemplates&type=Code&ref=advsearch&l=&l= 8>`__.

.. patch:: caddyfile

``caddyfile``
=============

File: ``apps/caddy/Caddyfile``

Add here Caddy directives to redirect traffic from the outside to your service containers. You should make use of the "proxy" snippet that simplifies configuration and automatically configures logging. Also, make sure to use the ``$default_site_port`` environment variable to make sure that your service will be accessible both when HTTPS is enabled or disabled. For instance::

    {{ MYPLUGIN_HOST }}{$default_site_port} {
        import proxy "myservice:8000"
    }

See the `Caddy reference documentation <https://caddyserver.com/docs/caddyfile>`__ for more information.

.. patch:: caddyfile-cms

``caddyfile-cms``
=================

File: ``apps/caddy/Caddyfile``

.. patch:: caddyfile-global

``caddyfile-global``
====================

File: ``apps/caddy/Caddyfile``

.. patch:: caddyfile-lms

``caddyfile-lms``
=================

File: ``apps/caddy/Caddyfile``

.. patch:: caddyfile-proxy

``caddyfile-proxy``
===========================

File: ``apps/caddy/Caddyfile``

.. patch:: cms-env

``cms-env``
===========

File: ``apps/openedx/config/cms.env.yml``

.. patch:: cms-env-features

``cms-env-features``
====================

File: ``apps/openedx/config/cms.env.yml``

.. patch:: common-env-features

``common-env-features``
=======================

Files: ``apps/openedx/config/cms.env.yml``, ``apps/openedx/config/lms.env.yml``

.. patch:: dev-docker-compose-jobs-services

``dev-docker-compose-jobs-services``
====================================

File: ``dev/docker-compose.jobs.yml``

.. patch:: granian-config

``granian-config``
==================

File: ``apps/openedx/granian-config``

A file used to extend or override the Granian configuration.

Check the Granian documentation for the `list of available options <https://github.com/emmett-framework/granian>`__.

.. patch:: k8s-cronjobs

``k8s-cronjobs``
================

File: ``k8s/cronjobs.yml``

Add Kubernetes ``CronJob`` resources here. Like other Tutor resources, they are created by ``tutor k8s start`` and deleted by ``tutor k8s stop``. Jobs spawned by a CronJob do not block ``tutor k8s do`` commands.

.. patch:: k8s-deployments

``k8s-deployments``
===================

File: ``k8s/deployments.yml``

.. patch:: k8s-jobs

``k8s-jobs``
============

File: ``k8s/jobs.yml``

.. patch:: k8s-override

``k8s-override``
================

File: ``k8s/override.yml``

Any Kubernetes resource definition in this patch will override the resource defined by Tutor, provided that their names match. See :ref:`Customizing Kubernetes resources <customizing_kubernetes_sources>` for an example.

.. patch:: k8s-services

``k8s-services``
================

File: ``k8s/services.yml``

.. patch:: k8s-volumes

``k8s-volumes``
===============

File: ``k8s/volumes.yml``

.. patch:: kustomization

``kustomization``
=================

File: ``kustomization.yml``

.. patch:: kustomization-commonlabels

``kustomization-commonlabels``
==============================

File: ``kustomization.yml``

.. warning::
   ``kustomization-commonlabels`` is deprecated and will be removed in the next major release. 
   Please use ``kustomization-labels`` for adding custom labels.

``kustomization-labels``
==============================

File: ``kustomization.yml``


.. patch:: kustomization-configmapgenerator

``kustomization-configmapgenerator``
====================================

File: ``kustomization.yml``

.. patch:: kustomization-patches

``kustomization-patches``
=========================================

File: ``kustomization.yml``

This can be used to add more Kustomization patches. See more details `here <https://kubectl.docs.kubernetes.io/references/kustomize/kustomization/patches/>`__.

.. patch:: kustomization-resources

``kustomization-resources``
===========================

File: ``kustomization.yml``

.. patch:: lms-env

``lms-env``
===========

File: ``apps/openedx/config/lms.env.yml``

.. patch:: lms-env-features

``lms-env-features``
====================

File: ``apps/openedx/config/lms.env.yml``

.. patch:: local-docker-compose-caddy-aliases

``local-docker-compose-caddy-aliases``
======================================

File: ``local/docker-compose.prod.yml``

.. patch:: local-docker-compose-cms-dependencies

``local-docker-compose-cms-dependencies``
=========================================

File: ``local/docker-compose.yml``

.. patch:: local-docker-compose-dev-services

``local-docker-compose-dev-services``
=====================================

File: ``dev/docker-compose.yml``

.. patch:: local-docker-compose-jobs-services

``local-docker-compose-jobs-services``
======================================

File: ``local/docker-compose.jobs.yml``

.. patch:: local-docker-compose-lms-dependencies

``local-docker-compose-lms-dependencies``
=========================================

File: ``local/docker-compose.yml``

.. patch:: local-docker-compose-permissions-command

``local-docker-compose-permissions-command``
============================================

File: ``apps/permissions/setowners.sh``

Add commands to this script to set ownership of bind-mounted docker-compose volumes at runtime. See :patch:`local-docker-compose-permissions-volumes`.


.. patch:: local-docker-compose-permissions-volumes

``local-docker-compose-permissions-volumes``
============================================

File: ``local/docker-compose.yml``

Add bind-mounted volumes to this patch to set their owners properly. See :patch:`local-docker-compose-permissions-command`.

.. patch:: local-docker-compose-prod-services

``local-docker-compose-prod-services``
======================================

File: ``local/docker-compose.prod.yml``

.. patch:: local-docker-compose-services

``local-docker-compose-services``
=================================

File: ``local/docker-compose.yml``

.. patch:: openedx-auth

``openedx-auth``
================

File: ``apps/openedx/config/partials/auth.yml``

.. patch:: openedx-cms-common-settings

``openedx-cms-common-settings``
===============================

File: ``apps/openedx/settings/partials/common_cms.py``

.. patch:: openedx-cms-development-settings

``openedx-cms-development-settings``
====================================

File: ``apps/openedx/settings/cms/development.py``

.. patch:: openedx-cms-production-settings

``openedx-cms-production-settings``
===================================

File: ``apps/openedx/settings/cms/production.py``

.. patch:: openedx-common-assets-settings

``openedx-common-assets-settings``
==================================

File: ``build/openedx/settings/partials/assets.py``


.. patch:: openedx-common-i18n-settings

``openedx-common-i18n-settings``
================================

File: ``build/openedx/settings/partials/i18n.py``

.. patch:: openedx-common-settings

``openedx-common-settings``
===========================

File: ``apps/openedx/settings/partials/common_all.py``

.. patch:: openedx-dev-dockerfile-post-python-requirements

``openedx-dev-dockerfile-post-python-requirements``
===================================================

File: ``build/openedx/Dockerfile``

.. patch:: openedx-development-settings

``openedx-development-settings``
================================

Files: ``apps/openedx/settings/cms/development.py``, ``apps/openedx/settings/lms/development.py``

.. patch:: openedx-dockerfile

``openedx-dockerfile``
======================

File: ``build/openedx/Dockerfile``

Runs late in the ``production`` stage and early in the ``development`` stage, as the unprivileged ``app`` user.
Production assets are only present in the ``production`` stage: in the ``development`` stage, ``/openedx/staticfiles`` is empty and assets are built after this patch.
Node.js is **not** available here: it only exists in the separate ``pre-assets`` and ``assets`` build stages.
Plugins that need to run ``npm`` should patch :patch:`openedx-dockerfile-pre-assets` instead.

.. patch:: openedx-dockerfile-final

``openedx-dockerfile-final``
============================

File: ``build/openedx/Dockerfile``

Runs at the end of the ``final`` stage, as the unprivileged ``app`` user.
Node.js is **not** available here (the ``final`` stage inherits from ``production``).
Plugins that need to run ``npm`` should patch :patch:`openedx-dockerfile-pre-assets` instead.

.. patch:: openedx-dockerfile-git-patches-default

``openedx-dockerfile-git-patches-default``
==========================================

File: ``build/openedx/Dockerfile``

.. patch:: openedx-dockerfile-minimal

``openedx-dockerfile-minimal``
==============================

File: ``build/openedx/Dockerfile``

.. patch:: openedx-dockerfile-post-git-checkout

``openedx-dockerfile-post-git-checkout``
========================================

File: ``build/openedx/Dockerfile``

.. patch:: openedx-dockerfile-post-python-requirements

``openedx-dockerfile-post-python-requirements``
===============================================

File: ``build/openedx/Dockerfile``

.. patch:: openedx-dockerfile-pre-assets

``openedx-dockerfile-pre-assets``
=================================

File: ``build/openedx/Dockerfile``

Runs at the end of the ``pre-assets`` build stage, before webpack, SCSS and
``collectstatic``. This stage is shared by the production and development images.
Node.js, ``node_modules``, the Python venv, and the edx-platform source are all
available here. This is the right place for plugins
to run ``npm`` or otherwise extend the asset build. Commands run as ``root``;
the stage creates an ``app`` user with no fixed uid so that ``USER app`` and
``--chown=app:app`` keep working. Only files written under ``/openedx`` and
``/mnt`` are carried into the final images: system packages installed with
``apt`` and ``ENV`` instructions do not propagate.

.. patch:: openedx-lms-common-settings

``openedx-lms-common-settings``
===============================

File: ``apps/openedx/settings/partials/common_lms.py``

Python-formatted LMS settings used both in production and development.

.. patch:: openedx-lms-development-settings

``openedx-lms-development-settings``
====================================

File: ``apps/openedx/settings/lms/development.py``

Python-formatted LMS settings in development. Values defined here override the values from :patch:`openedx-lms-common-settings` or :patch:`openedx-lms-production-settings`.

.. patch:: openedx-lms-production-settings

``openedx-lms-production-settings``
===================================

File: ``apps/openedx/settings/lms/production.py``

Python-formatted LMS settings in production. Values defined here override the values from :patch:`openedx-lms-common-settings`.

``redis-conf``
==============

File: ``apps/redis/redis.conf``

Implement this patch to override hard-coded Redis configuration values. See the `Redis configuration reference <https://redis.io/docs/management/config-file/>`__`.
