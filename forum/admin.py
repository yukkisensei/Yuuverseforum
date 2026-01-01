from django.contrib import admin

from .models import Category, Comment, OneTimeCode, Post, PostTranslation, Tag, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'display_name', 'language', 'theme', 'email_verified')
    search_fields = ('user__username', 'display_name')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'language', 'created_at', 'is_pinned')
    list_filter = ('category', 'language', 'is_pinned')
    search_fields = ('title', 'content', 'author__username')
    filter_horizontal = ('tags',)


@admin.register(PostTranslation)
class PostTranslationAdmin(admin.ModelAdmin):
    list_display = ('post', 'language', 'is_ai', 'created_by', 'updated_at')
    list_filter = ('language', 'is_ai')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('post', 'author', 'created_at', 'is_hidden')
    list_filter = ('is_hidden',)
    search_fields = ('content', 'author__username')


@admin.register(OneTimeCode)
class OneTimeCodeAdmin(admin.ModelAdmin):
    list_display = ('email', 'purpose', 'created_at', 'expires_at', 'is_used')
    list_filter = ('purpose', 'is_used')
    search_fields = ('email',)
