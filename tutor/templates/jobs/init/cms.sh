wait-for-tcp {{ MYSQL_HOST }}:{{ MYSQL_PORT }}

echo "Loading settings $DJANGO_SETTINGS_MODULE"

./manage.py cms migrate

# Fix incorrect uploaded file path
if [ -d /openedx/data/uploads/ ]; then
  if [ -n "$(ls -A /openedx/data/uploads/)" ]; then
    echo "Migrating CMS uploaded files to shared directory"
    mv /openedx/data/uploads/* /openedx/media/
    rm -rf /openedx/data/uploads/
  fi
fi

# Run all remaining steps in a single Django process: each `./manage.py` call boots
# Django from scratch, which takes several seconds.
cat <<'TUTOR_CMS_INIT_EOF' > /tmp/tutor_cms_init.py
from django.core.management import call_command

# Schedule Studio search index population. Index creation and configuration
# are already handled by the post_migrate signal during `cms migrate` above;
# this enqueues a Celery task that cms-worker consumes to populate the index
# incrementally in the background.
call_command("reindex_studio")

# Reindexing may take a long time (e.g. in development, where Celery tasks run
# synchronously): don't reuse database connections that may have timed out
from django.db import connections
connections.close_all()
{% if OPENEDX_INIT_REINDEX_COURSES %}
# Create the courseware content index
call_command("reindex_course", "--active")
connections.close_all()
{% else %}
print("Skipping courseware content reindex (OPENEDX_INIT_REINDEX_COURSES=false)")
{% endif %}

# Load default policies and static role/permission definitions for the Open edX Authorization framework
import importlib.metadata
try:
    importlib.metadata.distribution("openedx-authz")
except importlib.metadata.PackageNotFoundError:
    print("openedx-authz package is not installed, skipping loading default policies and authorization schema")
    raise SystemExit(1)
call_command("load_policies")
call_command("load_authz_schema")
TUTOR_CMS_INIT_EOF
# Run the script from its file, such that tracebacks include the failing lines
PYTHONUNBUFFERED=1 ./manage.py cms shell --no-imports -c \
  "import pathlib; p = '/tmp/tutor_cms_init.py'; exec(compile(pathlib.Path(p).read_bytes(), p, 'exec'))"
