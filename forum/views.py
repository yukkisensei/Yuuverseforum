from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .forms import (
    CommentForm,
    EmailCodeForm,
    LoginForm,
    PasswordResetConfirmForm,
    PasswordResetRequestForm,
    PostForm,
    ProfileForm,
    RegisterForm,
    TranslationForm,
)
from .models import Category, OneTimeCode, Post, PostTranslation, Tag
from .utils import (
    create_one_time_code,
    get_language_choices,
    is_moderator,
    rate_limit,
    send_code_email,
)


def _get_active_language(request):
    return getattr(request, 'active_language', settings.LANGUAGE_CODE)


def _apply_display(post, language):
    post.display_title = post.title
    post.display_content = post.content
    post.display_language = post.language
    post.display_is_ai = False
    post.display_is_translation = False
    if language and language != post.language:
        translation = post.translations.filter(language=language).first()
        if translation:
            post.display_title = translation.title
            post.display_content = translation.content
            post.display_language = translation.language
            post.display_is_ai = translation.is_ai
            post.display_is_translation = True


def home(request):
    language = _get_active_language(request)
    topic_cards = (
        Category.objects.filter(is_active=True)
        .annotate(post_count=Count('posts'))
        .order_by('name')
    )
    posts = (
        Post.objects.select_related('author', 'category')
        .prefetch_related('tags', 'translations')
        .all()[:12]
    )
    for post in posts:
        _apply_display(post, language)
    return render(
        request,
        'forum/home.html',
        {
            'topic_cards': topic_cards,
            'posts': posts,
        },
    )


def category_detail(request, slug):
    language = _get_active_language(request)
    category = get_object_or_404(Category, slug=slug, is_active=True)
    posts = (
        Post.objects.filter(category=category)
        .select_related('author', 'category')
        .prefetch_related('tags', 'translations')
    )
    for post in posts:
        _apply_display(post, language)
    return render(
        request,
        'forum/category.html',
        {
            'category': category,
            'posts': posts,
        },
    )


def post_detail(request, post_id):
    language = _get_active_language(request)
    post = get_object_or_404(
        Post.objects.select_related('author', 'category').prefetch_related(
            'tags', 'translations', 'comments'
        ),
        pk=post_id,
    )
    _apply_display(post, language)
    translation = None
    if post.display_is_translation:
        translation = post.translations.filter(language=language).first()
    comments = post.comments.filter(is_hidden=False).select_related('author')
    comment_form = CommentForm()
    can_edit = request.user.is_authenticated and (
        request.user == post.author or is_moderator(request.user)
    )
    can_translate = is_moderator(request.user)
    return render(
        request,
        'forum/post_detail.html',
        {
            'post': post,
            'comments': comments,
            'comment_form': comment_form,
            'can_edit': can_edit,
            'can_translate': can_translate,
            'translation': translation,
        },
    )


@login_required
def post_create(request):
    if request.method == 'POST':
        if not rate_limit(request, 'post-create', limit=5, window=60):
            messages.error(request, 'Too many posts. Please wait and try again.')
            return redirect('home')
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            _apply_new_tags(post, request.POST.get('new_tags', ''))
            messages.success(request, 'Post published.')
            return redirect('post-detail', post_id=post.id)
    else:
        form = PostForm()
    return render(
        request,
        'forum/post_form.html',
        {
            'form': form,
            'title': 'Create post',
            'submit_label': 'Publish',
        },
    )


@login_required
def post_edit(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author and not is_moderator(request.user):
        return HttpResponseForbidden('Not allowed.')
    if request.method == 'POST':
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            post = form.save()
            _apply_new_tags(post, request.POST.get('new_tags', ''))
            messages.success(request, 'Post updated.')
            return redirect('post-detail', post_id=post.id)
    else:
        form = PostForm(instance=post)
    return render(
        request,
        'forum/post_form.html',
        {
            'form': form,
            'post': post,
            'title': 'Edit post',
            'submit_label': 'Save changes',
        },
    )


@login_required
def post_delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author and not is_moderator(request.user):
        return HttpResponseForbidden('Not allowed.')
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Post deleted.')
        return redirect('home')
    return render(request, 'forum/post_delete.html', {'post': post})


@login_required
@require_POST
def comment_create(request, post_id):
    if not rate_limit(request, 'comment-create', limit=8, window=60):
        messages.error(request, 'Slow down. Please wait before commenting again.')
        return redirect('post-detail', post_id=post_id)
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        messages.success(request, 'Comment added.')
    return redirect('post-detail', post_id=post_id)


@login_required
def translation_edit(request, post_id, language=None):
    if not is_moderator(request.user):
        return HttpResponseForbidden('Not allowed.')
    post = get_object_or_404(Post, pk=post_id)
    translation = None
    if language:
        translation = PostTranslation.objects.filter(
            post=post, language=language
        ).first()
    if request.method == 'POST':
        form = TranslationForm(request.POST, instance=translation)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.post = post
            saved.created_by = request.user
            saved.save()
            messages.success(request, 'Translation saved.')
            return redirect('post-detail', post_id=post.id)
    else:
        form = TranslationForm(instance=translation)
    return render(
        request,
        'forum/translation_form.html',
        {
            'form': form,
            'post': post,
            'title': 'Translation',
        },
    )


def search(request):
    query = request.GET.get('q', '').strip()
    posts = []
    if query:
        posts = (
            Post.objects.select_related('author', 'category')
            .prefetch_related('tags', 'translations')
            .filter(
                Q(title__icontains=query)
                | Q(content__icontains=query)
                | Q(tags__name__icontains=query)
            )
            .distinct()
        )
        language = _get_active_language(request)
        for post in posts:
            _apply_display(post, language)
    return render(
        request,
        'forum/search.html',
        {
            'query': query,
            'posts': posts,
        },
    )


def about(request):
    return render(request, 'forum/about.html')


def register(request):
    if request.method == 'POST':
        if not rate_limit(request, 'register', limit=5, window=60):
            messages.error(request, 'Too many attempts. Please try again later.')
            return redirect('register')
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data.get('email', '').strip()
            user.save()
            login(request, user)
            if user.email:
                code = create_one_time_code(user, user.email, 'verify_email')
                send_code_email(user.email, code, 'verify_email', user.username)
                messages.info(
                    request, 'We sent a verification code to your email address.'
                )
                return redirect('verify-email')
            messages.success(request, 'Account created.')
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'forum/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        if not rate_limit(request, 'login', limit=10, window=60):
            messages.error(request, 'Too many attempts. Please wait and try again.')
            return redirect('login')
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.user
            if is_moderator(user):
                if not user.email:
                    messages.error(
                        request,
                        'Admin and moderators must have a verified email to log in.',
                    )
                    return redirect('login')
                code = create_one_time_code(user, user.email, 'login_otp')
                send_code_email(user.email, code, 'login_otp', user.username)
                request.session['pending_login_user_id'] = user.id
                messages.info(request, 'Check your email for the login code.')
                return redirect('login-otp')
            login(request, user)
            return redirect('home')
    else:
        form = LoginForm()
    return render(request, 'forum/login.html', {'form': form})


def login_otp(request):
    user_id = request.session.get('pending_login_user_id')
    if not user_id:
        return redirect('login')
    user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = EmailCodeForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            otp = (
                OneTimeCode.objects.filter(
                    user=user,
                    email=user.email,
                    purpose='login_otp',
                    code=code,
                    is_used=False,
                )
                .order_by('-created_at')
                .first()
            )
            if not otp or otp.is_expired():
                messages.error(request, 'Invalid or expired code.')
            else:
                otp.is_used = True
                otp.save(update_fields=['is_used'])
                profile = getattr(user, 'profile', None)
                if profile and not profile.email_verified:
                    profile.email_verified = True
                    profile.save(update_fields=['email_verified'])
                request.session.pop('pending_login_user_id', None)
                login(request, user)
                messages.success(request, 'Login confirmed.')
                return redirect('home')
    else:
        form = EmailCodeForm()
    return render(request, 'forum/login_otp.html', {'form': form, 'user': user})


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def verify_email(request):
    if not request.user.email:
        messages.error(request, 'Add an email address first.')
        return redirect('profile')
    if request.method == 'POST':
        form = EmailCodeForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            otp = (
                OneTimeCode.objects.filter(
                    user=request.user,
                    email=request.user.email,
                    purpose='verify_email',
                    code=code,
                    is_used=False,
                )
                .order_by('-created_at')
                .first()
            )
            if not otp or otp.is_expired():
                messages.error(request, 'Invalid or expired code.')
            else:
                otp.is_used = True
                otp.save(update_fields=['is_used'])
                profile = request.user.profile
                profile.email_verified = True
                profile.save(update_fields=['email_verified'])
                messages.success(request, 'Email verified.')
                return redirect('profile')
    else:
        form = EmailCodeForm()
    return render(request, 'forum/verify_email.html', {'form': form})


@login_required
@require_POST
def resend_verification(request):
    if not request.user.email:
        messages.error(request, 'Add an email address first.')
        return redirect('profile')
    profile = request.user.profile
    if profile.email_verified:
        messages.info(request, 'Your email is already verified.')
        return redirect('profile')
    code = create_one_time_code(request.user, request.user.email, 'verify_email')
    send_code_email(request.user.email, code, 'verify_email', request.user.username)
    messages.info(request, 'Verification code sent.')
    return redirect('verify-email')


def password_reset_request(request):
    if request.method == 'POST':
        if not rate_limit(request, 'password-reset', limit=5, window=60):
            messages.error(request, 'Too many attempts. Try again later.')
            return redirect('password-reset')
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip()
            user = User.objects.filter(email__iexact=email).first()
            if user and getattr(user, 'profile', None) and user.profile.email_verified:
                code = create_one_time_code(user, user.email, 'password_reset')
                send_code_email(user.email, code, 'password_reset', user.username)
            request.session['password_reset_email'] = email
            messages.info(
                request,
                'If the email exists, a reset code has been sent.',
            )
            return redirect('password-reset-confirm')
    else:
        form = PasswordResetRequestForm()
    return render(request, 'forum/password_reset_request.html', {'form': form})


def password_reset_confirm(request):
    email = request.session.get('password_reset_email')
    if not email:
        return redirect('password-reset')
    if request.method == 'POST':
        form = PasswordResetConfirmForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            otp = (
                OneTimeCode.objects.filter(
                    email=email,
                    purpose='password_reset',
                    code=code,
                    is_used=False,
                )
                .order_by('-created_at')
                .first()
            )
            if not otp or otp.is_expired():
                messages.error(request, 'Invalid or expired code.')
            else:
                user = otp.user or User.objects.filter(email__iexact=email).first()
                if user:
                    user.set_password(form.cleaned_data['password1'])
                    user.save(update_fields=['password'])
                    otp.is_used = True
                    otp.save(update_fields=['is_used'])
                    messages.success(request, 'Password updated.')
                    return redirect('login')
                messages.error(request, 'Account not found.')
    else:
        form = PasswordResetConfirmForm()
    return render(request, 'forum/password_reset_confirm.html', {'form': form})


@login_required
def profile(request):
    profile_obj = request.user.profile
    previous_email = request.user.email
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=profile_obj)
        if form.is_valid():
            profile = form.save()
            if profile.user.email != previous_email:
                profile.email_verified = False
                profile.save(update_fields=['email_verified'])
                if profile.user.email:
                    code = create_one_time_code(
                        profile.user, profile.user.email, 'verify_email'
                    )
                    send_code_email(
                        profile.user.email,
                        code,
                        'verify_email',
                        profile.user.username,
                    )
                    messages.info(
                        request,
                        'We sent a verification code to your updated email.',
                    )
            messages.success(request, 'Profile updated.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile_obj)
    return render(
        request,
        'forum/profile.html',
        {
            'form': form,
            'profile': profile_obj,
        },
    )


@require_POST
def set_language(request):
    language = request.POST.get('language', '').strip()
    choices = dict(get_language_choices())
    if language in choices:
        request.session['language'] = language
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            profile = request.user.profile
            profile.language = language
            profile.save(update_fields=['language'])
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    return redirect(next_url or 'home')


@require_POST
def set_theme(request):
    theme = request.POST.get('theme', '').strip()
    if theme in ['light', 'dark']:
        request.session['theme'] = theme
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            profile = request.user.profile
            profile.theme = theme
            profile.save(update_fields=['theme'])
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'theme': theme})
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    return redirect(next_url or 'home')


def _apply_new_tags(post, new_tags_raw):
    names = [
        tag.strip() for tag in (new_tags_raw or '').split(',') if tag.strip()
    ]
    if not names:
        return
    for name in names:
        slug = slugify(name)
        if not slug:
            continue
        tag, _created = Tag.objects.get_or_create(slug=slug, defaults={'name': name})
        post.tags.add(tag)
