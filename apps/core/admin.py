from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Permissões Orion', {
            'fields': ('is_portal_admin', 'is_guardian_admin', 'is_nivel2')
        }),
    )
    list_display = ['username', 'email', 'is_portal_admin', 'is_guardian_admin', 'is_nivel2', 'is_active']

    def get_initials(self):
        parts = self.get_full_name().split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[-1][0]}".upper()
        return self.username[:2].upper()