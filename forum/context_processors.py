from django.conf import settings

from .models import Category
from .utils import get_language_choices


def global_context(request):
    return {
        'site_name': getattr(settings, 'SITE_NAME', 'Yuuverse'),
        'language_choices': get_language_choices(),
        'active_language': getattr(request, 'active_language', settings.LANGUAGE_CODE),
        'theme': getattr(request, 'theme', 'light'),
        'categories': Category.objects.filter(is_active=True).order_by('name'),
    }
