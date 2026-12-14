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

# Schedule Studio search index population. Index creation and configuration
# are already handled by the post_migrate signal during `cms migrate` above;
# this enqueues a Celery task that cms-worker consumes to populate the index
# incrementally in the background.
./manage.py cms reindex_studio
{% if OPENEDX_INIT_REINDEX_COURSES %}
# Create the courseware content index
./manage.py cms reindex_course --active
{% else %}
echo "Skipping courseware content reindex (OPENEDX_INIT_REINDEX_COURSES=false)"
{% endif %}

# Load default policies and static role/permission definitions for the Open edX Authorization framework
# Check if openedx-authz package is installed if not skip loading policies and exit
if python -c "import pkg_resources; pkg_resources.require('openedx-authz')" 2>/dev/null; then
    ./manage.py cms load_policies
    ./manage.py cms load_authz_schema
else
    echo "openedx-authz package is not installed, skipping loading default policies and authorization schema"
    exit 1
fi
