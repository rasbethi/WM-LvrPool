from decimal import Decimal

from rest_framework import serializers

from apps.academics.serializers import AcademicSerializer
from apps.modules.models import ModuleOffering, TeachingAssignment
from apps.modules.serializers import ModuleSerializer
from apps.years.models import AcademicYear
from apps.years.serializers import AcademicYearSerializer

from .planning_services import (
    academic_eligible_for_module,
    total_assigned_for_offering,
    validate_assignment_hours,
)


class ModuleOfferingSerializer(serializers.ModelSerializer):
    module_detail = ModuleSerializer(source="module", read_only=True)
    academic_year_detail = AcademicYearSerializer(source="academic_year", read_only=True)
    total_assigned_hours = serializers.SerializerMethodField()
    remaining_hours = serializers.SerializerMethodField()

    class Meta:
        model = ModuleOffering
        fields = [
            "id",
            "module",
            "module_detail",
            "academic_year",
            "academic_year_detail",
            "semester",
            "required_hours",
            "total_assigned_hours",
            "remaining_hours",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_total_assigned_hours(self, obj: ModuleOffering) -> str:
        total = total_assigned_for_offering(obj)
        return str(total)

    def get_remaining_hours(self, obj: ModuleOffering) -> str:
        total = total_assigned_for_offering(obj)
        rem = obj.required_hours - total
        return str(rem)


class ModuleOfferingWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModuleOffering
        fields = ["id", "module", "academic_year", "semester", "required_hours"]

    def validate_academic_year(self, year: AcademicYear):
        if year.is_locked:
            raise serializers.ValidationError("This academic year is locked.")
        return year

    def validate_required_hours(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Required hours cannot be negative.")
        return value

    def validate(self, attrs):
        instance = self.instance
        module = attrs.get("module") or (instance.module if instance else None)
        academic_year = attrs.get("academic_year") or (instance.academic_year if instance else None)
        semester = (attrs.get("semester") if "semester" in attrs else (instance.semester if instance else "")) or ""

        if module and academic_year:
            conflicts = ModuleOffering.objects.filter(
                module=module,
                academic_year=academic_year,
            )
            if instance is not None:
                conflicts = conflicts.exclude(pk=instance.pk)

            # Prevent mixing a blank "full year" entry with semester-specific entries for the same module/year.
            if semester == "":
                if conflicts.exclude(semester="").exists():
                    raise serializers.ValidationError(
                        "A semester-specific teaching plan already exists for this module and year. "
                        "Delete/update those entries before creating a full-year entry."
                    )
            else:
                if conflicts.filter(semester="").exists():
                    raise serializers.ValidationError(
                        "A full-year teaching plan already exists for this module and year. "
                        "Update/delete it before creating a semester-specific entry."
                    )

        if instance is None:
            return attrs
        new_req = attrs.get("required_hours", instance.required_hours)
        total = total_assigned_for_offering(instance)
        if new_req < total:
            raise serializers.ValidationError(
                f"Required hours cannot be less than total already assigned ({total})."
            )
        return attrs


class TeachingAssignmentSerializer(serializers.ModelSerializer):
    offering_detail = ModuleOfferingSerializer(source="offering", read_only=True)
    academic_detail = AcademicSerializer(source="academic", read_only=True)

    class Meta:
        model = TeachingAssignment
        fields = [
            "id",
            "offering",
            "offering_detail",
            "academic",
            "academic_detail",
            "assigned_hours",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class TeachingAssignmentWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeachingAssignment
        fields = ["id", "offering", "academic", "assigned_hours"]

    def validate_offering(self, offering: ModuleOffering):
        if offering.academic_year.is_locked:
            raise serializers.ValidationError("This academic year is locked.")
        return offering

    def validate_assigned_hours(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Assigned hours cannot be negative.")
        return value

    def validate(self, attrs):
        offering = attrs.get("offering") or (self.instance.offering if self.instance else None)
        academic = attrs.get("academic") or (self.instance.academic if self.instance else None)
        assigned_hours = attrs.get("assigned_hours")
        if assigned_hours is None and self.instance:
            assigned_hours = self.instance.assigned_hours
        if offering is None or academic is None or assigned_hours is None:
            return attrs

        if not academic_eligible_for_module(academic.id, offering.module_id):
            raise serializers.ValidationError(
                {"academic": "This academic is not eligible for this module. Add eligibility first."}
            )

        try:
            validate_assignment_hours(
                offering,
                assigned_hours,
                exclude_assignment_id=self.instance.pk if self.instance else None,
            )
        except ValueError as e:
            raise serializers.ValidationError(str(e)) from e
        return attrs
