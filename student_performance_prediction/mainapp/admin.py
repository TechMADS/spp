from django.contrib import admin
from .models import AdminProfile


@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):

    # Columns shown in admin list page
    list_display = (
        'user',
        'role',
        'phone',
        'is_active',
        'created_at'
    )

    # Search bar
    search_fields = (
        'user__username',
        'role',
        'designation',
        'phone'
    )

    # Filter options (right side)
    list_filter = (
        'role',
        'is_active',
        'created_at'
    )

    # Read-only fields
    readonly_fields = (
        'created_at',
        'updated_at'
    )
