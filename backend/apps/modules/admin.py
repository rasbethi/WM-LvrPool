from django.contrib import admin
from .models import Module, Eligibility, ModuleOffering, TeachingAssignment


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "department", "credit_hours", "is_active"]


@admin.register(Eligibility)
class EligibilityAdmin(admin.ModelAdmin):
    list_display = ["academic", "module"]


@admin.register(ModuleOffering)
class ModuleOfferingAdmin(admin.ModelAdmin):
    list_display = ["module", "academic_year", "semester", "required_hours"]
    list_filter = ["academic_year"]


@admin.register(TeachingAssignment)
class TeachingAssignmentAdmin(admin.ModelAdmin):
    list_display = ["offering", "academic", "assigned_hours"]
    list_filter = ["offering__academic_year"]
