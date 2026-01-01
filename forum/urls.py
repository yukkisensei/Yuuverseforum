from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('search/', views.search, name='search'),
    path('category/<slug:slug>/', views.category_detail, name='category'),
    path('post/new/', views.post_create, name='post-create'),
    path('post/<int:post_id>/', views.post_detail, name='post-detail'),
    path('post/<int:post_id>/edit/', views.post_edit, name='post-edit'),
    path('post/<int:post_id>/delete/', views.post_delete, name='post-delete'),
    path('post/<int:post_id>/comment/', views.comment_create, name='comment-create'),
    path(
        'post/<int:post_id>/translate/',
        views.translation_edit,
        name='translation-create',
    ),
    path(
        'post/<int:post_id>/translate/<str:language>/',
        views.translation_edit,
        name='translation-edit',
    ),
    path('auth/register/', views.register, name='register'),
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('auth/login-otp/', views.login_otp, name='login-otp'),
    path('auth/verify-email/', views.verify_email, name='verify-email'),
    path(
        'auth/resend-verification/',
        views.resend_verification,
        name='resend-verification',
    ),
    path('auth/password-reset/', views.password_reset_request, name='password-reset'),
    path(
        'auth/password-reset/confirm/',
        views.password_reset_confirm,
        name='password-reset-confirm',
    ),
    path('profile/', views.profile, name='profile'),
    path('preferences/language/', views.set_language, name='set-language'),
    path('preferences/theme/', views.set_theme, name='set-theme'),
]
