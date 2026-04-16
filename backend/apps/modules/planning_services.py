"""Helpers for module workload planning (additive feature; independent of WorkloadAllocation)."""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from django.db.models import Sum

from apps.academics.models import Academic
from apps.modules.models import Eligibility, ModuleOffering, TeachingAssignment


def total_assigned_for_offering(offering: ModuleOffering, exclude_assignment_id: Optional[int] = None) -> Decimal:
    qs = TeachingAssignment.objects.filter(offering=offering)
    if exclude_assignment_id is not None:
        qs = qs.exclude(pk=exclude_assignment_id)
    agg = qs.aggregate(s=Sum("assigned_hours"))["s"]
    return agg if agg is not None else Decimal("0")


def academic_eligible_for_module(academic_id: int, module_id: int) -> bool:
    return Eligibility.objects.filter(academic_id=academic_id, module_id=module_id).exists()


def validate_assignment_hours(
    offering: ModuleOffering,
    assigned_hours: Decimal,
    exclude_assignment_id: Optional[int] = None,
) -> None:
    """Raise ValueError if new total would exceed offering.required_hours."""
    current = total_assigned_for_offering(offering, exclude_assignment_id=exclude_assignment_id)
    if current + assigned_hours > offering.required_hours:
        raise ValueError(
            f"Total assigned hours ({current + assigned_hours}) would exceed required hours ({offering.required_hours})."
        )


def assignments_total_for_academic_year(academic: Academic, academic_year_id: int) -> Decimal:
    """Sum of assigned_hours across all teaching assignments for this academic in the year."""
    agg = (
        TeachingAssignment.objects.filter(
            academic=academic,
            offering__academic_year_id=academic_year_id,
        ).aggregate(s=Sum("assigned_hours"))["s"]
    )
    return agg if agg is not None else Decimal("0")
