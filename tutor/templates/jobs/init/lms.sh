wait-for-tcp {{ MYSQL_HOST }}:{{ MYSQL_PORT }}

{%- if MONGODB_HOST.startswith("mongodb+srv://") %}
echo "MongoDB is using SRV records, so we cannot wait for it to be ready"
{%- elif ',' in MONGODB_HOST %}
echo "Waiting for MongoDB (replica set, checking all members)"
{%- for host in MONGODB_HOST.split(',') %}
wait-for-tcp {{ host.strip() }}:{{ MONGODB_PORT }}
{%- endfor %}
{%- else %}
wait-for-tcp {{ MONGODB_HOST }}:{{ MONGODB_PORT }}
{%- endif %}

echo "Loading settings $DJANGO_SETTINGS_MODULE"

./manage.py lms migrate

# Fix incorrect uploaded file path
if [ -d /openedx/data/uploads/ ]; then
  if [ -n "$(ls -A /openedx/data/uploads/)" ]; then
    echo "Migrating LMS uploaded files to shared directory"
    mv /openedx/data/uploads/* /openedx/media/
    rm -rf /openedx/data/uploads/
  fi
fi

# Run all remaining steps in a single Django process: each `./manage.py` call boots
# Django from scratch, which takes several seconds.
cat <<'TUTOR_LMS_INIT_EOF' > /tmp/tutor_lms_init.py
from django.core.management import call_command

# Point the SITE_ID site at the LMS domain instead of the default "example.com"
# site that Django auto-creates during the first migration. Otherwise, code paths
# that run outside of an HTTP request (e.g. bulk emails sent from Celery workers)
# fall back to SITE_ID and send links/branding for "example.com".
# https://github.com/overhangio/tutor/issues/1182
def _tutor_fix_site_id():
    from django.conf import settings
    from django.contrib.sites.models import Site
    site_id = settings.SITE_ID
    domain = settings.LMS_BASE
    name = str(settings.PLATFORM_NAME)[:Site._meta.get_field('name').max_length]
    current = Site.objects.filter(pk=site_id).first()
    existing = Site.objects.filter(domain=domain).first()
    current_domain = current.domain if current else None
    if existing and existing.pk == site_id:
        print(f'SITE_ID {site_id} already points at {domain}')
    elif existing:
        # Two sites exist: the SITE_ID site and a separate site for the LMS domain.
        # Both may have data attached (SiteConfiguration, themes, ...), so we cannot
        # safely guess which to keep. Leave the database untouched and let the
        # operator decide.
        print('WARNING: cannot automatically fix SITE_ID: two candidate sites exist.')
        print(f'WARNING:   - SITE_ID={site_id} currently points at site id={current.pk if current else None} ({current_domain!r})')
        print(f'WARNING:   - the LMS domain {domain!r} is site id={existing.pk}')
        print('WARNING: the database was left unchanged. Request-less features (e.g. bulk')
        print(f'WARNING: email) will keep using {current_domain!r}.')
        print('WARNING: to fix, review both sites, delete the one you do not need, and set')
        print('WARNING: SITE_ID (via a plugin) to the id of the site you keep.')
    elif current is None:
        Site.objects.create(pk=site_id, domain=domain, name=name)
        print(f'Created site id={site_id} for {domain}')
    elif current.domain == 'example.com':
        current.domain = domain
        current.name = name
        current.save()
        print(f'Renamed default site id={site_id} from example.com to {domain}')
    else:
        print(f'SITE_ID {site_id} points at {current.domain} - leaving unchanged')
_tutor_fix_site_id()

# Create meilisearch indexes
import search.meilisearch
search.meilisearch.create_indexes()

# Create waffle switches to enable some features, if they have not been explicitly defined before
# Completion tracking: add green ticks to every completed unit
from waffle import get_waffle_switch_model
if not get_waffle_switch_model().objects.filter(name="completion.enable_completion_tracking").exists():
    call_command("waffle_switch", "completion.enable_completion_tracking", "on", "--create")

# Load default policies and static role/permission definitions for the Open edX Authorization framework
import importlib.metadata
try:
    importlib.metadata.distribution("openedx-authz")
    openedx_authz_installed = True
except importlib.metadata.PackageNotFoundError:
    openedx_authz_installed = False
if openedx_authz_installed:
    call_command("load_policies")
    call_command("load_authz_schema")

# Service users, OAuth2 applications and waffle flags declared by Tutor and plugins
{{ openedx_lms_init_script() }}

if not openedx_authz_installed:
    print("openedx-authz package is not installed, skipping loading default policies and authorization schema")
    raise SystemExit(1)
TUTOR_LMS_INIT_EOF
# Run the script from its file, such that tracebacks include the failing lines
PYTHONUNBUFFERED=1 ./manage.py lms shell --no-imports -c \
  "import pathlib; p = '/tmp/tutor_lms_init.py'; exec(compile(pathlib.Path(p).read_bytes(), p, 'exec'))"
