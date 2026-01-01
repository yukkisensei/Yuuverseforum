import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import Category, UserProfile

DEFAULT_CATEGORIES = [
    ('Code', 'code'),
    ('Game', 'game'),
    ('Anime', 'anime'),
    ('Film', 'film'),
    ('Music', 'music'),
    ('Art', 'art'),
    ('Science', 'science'),
    ('Technology', 'technology'),
    ('Study', 'study'),
    ('News', 'news'),
    ('Q and A', 'q-and-a'),
]

DEFAULT_ADMIN = {
    'username': os.environ.get('DEFAULT_ADMIN_USERNAME', 'yuu'),
    'password': os.environ.get('DEFAULT_ADMIN_PASSWORD', 'Yukki_1802'),
    'email': os.environ.get('DEFAULT_ADMIN_EMAIL', ''),
}

DEFAULT_MODS = [
    {
        'username': os.environ.get('DEFAULT_MOD1_USERNAME', 'kuzei13'),
        'password': os.environ.get('DEFAULT_MOD1_PASSWORD', 'Lammk36'),
        'email': os.environ.get('DEFAULT_MOD1_EMAIL', ''),
    },
    {
        'username': os.environ.get('DEFAULT_MOD2_USERNAME', 'namdev'),
        'password': os.environ.get('DEFAULT_MOD2_PASSWORD', 'Vps123@'),
        'email': os.environ.get('DEFAULT_MOD2_EMAIL', ''),
    },
]


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_migrate)
def create_defaults(sender, **kwargs):
    if sender.name != 'forum':
        return
    for name, slug in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={'name': name})
    moderator_group, _created = Group.objects.get_or_create(name='moderator')
    _ensure_default_accounts(moderator_group)


def _ensure_default_accounts(moderator_group):
    user_model = get_user_model()
    reset_passwords = os.environ.get('RESET_DEFAULT_PASSWORDS', '0') == '1'

    _ensure_user(
        user_model,
        DEFAULT_ADMIN['username'],
        DEFAULT_ADMIN['password'],
        DEFAULT_ADMIN['email'],
        is_staff=True,
        is_superuser=True,
        groups=[],
        reset_password=reset_passwords,
    )

    for mod in DEFAULT_MODS:
        _ensure_user(
            user_model,
            mod['username'],
            mod['password'],
            mod['email'],
            is_staff=False,
            is_superuser=False,
            groups=[moderator_group],
            reset_password=reset_passwords,
        )


def _ensure_user(
    user_model,
    username,
    password,
    email,
    is_staff=False,
    is_superuser=False,
    groups=None,
    reset_password=False,
):
    if not username or not password:
        return
    username = username.strip()
    email = (email or '').strip()
    defaults = {'email': email} if email else {}
    user, created = user_model.objects.get_or_create(
        username=username, defaults=defaults
    )
    changed = False
    if created or reset_password:
        user.set_password(password)
        changed = True
    if email and user.email != email:
        user.email = email
        changed = True
    if user.is_staff != is_staff:
        user.is_staff = is_staff
        changed = True
    if user.is_superuser != is_superuser:
        user.is_superuser = is_superuser
        changed = True
    if not user.is_active:
        user.is_active = True
        changed = True
    if changed:
        user.save()
    if groups:
        user.groups.add(*groups)
    if not hasattr(user, 'profile'):
        UserProfile.objects.create(user=user)
