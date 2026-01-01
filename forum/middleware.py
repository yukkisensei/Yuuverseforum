from django.conf import settings
from django.utils import translation


def _get_profile(user):
    if user.is_authenticated and hasattr(user, 'profile'):
        return user.profile
    return None


class UserPreferenceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        profile = _get_profile(request.user)
        language = request.session.get('language') or (
            profile.language if profile else None
        )
        if not language:
            language = settings.LANGUAGE_CODE
        request.active_language = language
        translation.activate(language)
        request.LANGUAGE_CODE = language

        theme = request.session.get('theme') or (profile.theme if profile else None)
        request.theme = theme or 'light'

        response = self.get_response(request)
        translation.deactivate()
        return response
