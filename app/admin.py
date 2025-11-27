from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

class UserModel(UserAdmin):
    model = CustomUser

    # Columns in the user list page
    list_display = ['username', 'email', 'user_type', 'profile_pic', 'is_staff']

    # Fields shown when editing an existing user
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('user_type', 'profile_pic',),
        }),
    )

    # Fields shown when adding a new user
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('user_type', 'profile_pic',),
        }),
    )

admin.site.register(CustomUser, UserModel)
admin.site.register(Program)
admin.site.register(School_Year)
admin.site.register(Learning_Center)
admin.site.register(Student)
admin.site.register(Teacher)
admin.site.register(Sector)
admin.site.register(Admission)
admin.site.register(ProgramCategory)
admin.site.register(ProgramType)
admin.site.register(Intervention)
admin.site.register(ModeofDelivery)
admin.site.register(Region)
admin.site.register(Province)
admin.site.register(Municipality)
admin.site.register(Barangay)
admin.site.register(District)
admin.site.register(LivelihoodCategory)
admin.site.register(Livelihood)
