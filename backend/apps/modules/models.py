from decimal import Decimal

from django.db import models

from apps.departments.models import Department
from apps.academics.models import Academic
from apps.years.models import AcademicYear


class Module(models.Model):
    code = models.CharField(max_length=50, unique=True, blank=True, null=True)
    name = models.CharField(max_length=255)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="modules",
    )
    credit_hours = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "modules_module"
        ordering = ["name"]

    def __str__(self):
        return self.name or self.code or str(self.pk)


class Eligibility(models.Model):
    academic = models.ForeignKey(
        Academic,
        on_delete=models.CASCADE,
        related_name="eligibilities",
    )
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="eligibilities",
    )

    class Meta:
        db_table = "modules_eligibility"
        unique_together = [["academic", "module"]]

    def __str__(self):
        return f"{self.academic} - {self.module}"


class ModuleOffering(models.Model):
    """Required teaching hours for a module in a given academic year (optional semester split)."""

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="offerings",
    )
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name="module_offerings",
    )
    semester = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="Empty means full-year offering; otherwise e.g. S1, S2.",
    )
    required_hours = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "modules_moduleoffering"
        unique_together = [["module", "academic_year", "semester"]]
        ordering = ["academic_year", "module", "semester"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(required_hours__gte=Decimal("0")),
                name="modules_moduleoffering_required_hours_non_negative",
            ),
        ]

    def __str__(self):
        sem = f" ({self.semester})" if self.semester else ""
        return f"{self.module} — {self.academic_year}{sem}"


class TeachingAssignment(models.Model):
    """Portion of a module offering's hours assigned to an eligible academic."""

    offering = models.ForeignKey(
        ModuleOffering,
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    academic = models.ForeignKey(
        Academic,
        on_delete=models.CASCADE,
        related_name="teaching_assignments",
    )
    assigned_hours = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "modules_teachingassignment"
        unique_together = [["offering", "academic"]]
        ordering = ["offering", "academic"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(assigned_hours__gte=Decimal("0")),
                name="modules_teachingassignment_assigned_hours_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.academic} → {self.offering}"
