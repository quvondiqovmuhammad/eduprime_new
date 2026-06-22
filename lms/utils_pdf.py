import os
from io import BytesIO

from django.conf import settings
from django.template.loader import get_template
from xhtml2pdf import pisa


def _link_callback(uri, rel):
    """
    Convert HTML URIs to absolute filesystem paths so xhtml2pdf can
    load static and media files from disk instead of making HTTP requests.

    Handles two cases:
      - /static/...  → resolved against STATICFILES_DIRS / app static dirs
      - /media/...   → resolved against MEDIA_ROOT
    """
    # ── Resolve STATIC_URL → filesystem ──────────────────────────────────
    static_url = settings.STATIC_URL          # e.g. 'static/' or '/static/'
    media_url  = settings.MEDIA_URL           # e.g. '/media/'
    media_root = settings.MEDIA_ROOT

    # Normalise static_url so it always starts with '/'
    if not static_url.startswith('/'):
        static_url = '/' + static_url

    if uri.startswith(static_url):
        rel_path = uri[len(static_url):]      # strip the URL prefix

        # 1) Try STATICFILES_DIRS entries first (if defined)
        for static_dir in getattr(settings, 'STATICFILES_DIRS', []):
            candidate = os.path.join(str(static_dir), rel_path)
            if os.path.isfile(candidate):
                return candidate

        # 2) Try each installed app's static/ sub-directory
        from django.apps import apps
        for app_config in apps.get_app_configs():
            candidate = os.path.join(app_config.path, 'static', rel_path)
            if os.path.isfile(candidate):
                return candidate

        # 3) Try STATIC_ROOT (populated after collectstatic)
        static_root = getattr(settings, 'STATIC_ROOT', None)
        if static_root:
            candidate = os.path.join(str(static_root), rel_path)
            if os.path.isfile(candidate):
                return candidate

    # ── Resolve MEDIA_URL → filesystem ───────────────────────────────────
    elif uri.startswith(media_url):
        rel_path = uri[len(media_url):]
        candidate = os.path.join(str(media_root), rel_path)
        if os.path.isfile(candidate):
            return candidate

    # Fallback: return the original URI unchanged
    return uri


def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html     = template.render(context_dict)
    result   = BytesIO()

    pdf = pisa.pisaDocument(
        BytesIO(html.encode('UTF-8')),
        result,
        link_callback=_link_callback,
    )

    if not pdf.err:
        return result.getvalue()

    return None