"""
Module workload planning API (additive). Locked academic years block writes (same semantics as allocations).
"""
from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import User
from apps.users.permissions import IsAdminRole
from apps.years.models import AcademicYear

from .models import ModuleOffering, TeachingAssignment
from .module_planning_serializers import (
    ModuleOfferingSerializer,
    ModuleOfferingWriteSerializer,
    TeachingAssignmentSerializer,
    TeachingAssignmentWriteSerializer,
)
from .planning_services import assignments_total_for_academic_year

LOCKED_MESSAGE = "This academic year is locked. Viewing only."


def year_locked_response():
    return Response({"detail": LOCKED_MESSAGE}, status=status.HTTP_423_LOCKED)


def is_year_locked(academic_year_id: int) -> bool:
    try:
        return AcademicYear.objects.get(pk=academic_year_id).is_locked
    except AcademicYear.DoesNotExist:
        return False


class ModuleOfferingListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = ModuleOffering.objects.select_related(
            "module",
            "module__department",
            "academic_year",
        ).all()
        year = self.request.query_params.get("year") or self.request.query_params.get("academic_year")
        dept = self.request.query_params.get("dept") or self.request.query_params.get("department")
        module = self.request.query_params.get("module")
        if year:
            qs = qs.filter(academic_year_id=year)
        if dept:
            qs = qs.filter(module__department_id=dept)
        if module:
            qs = qs.filter(module_id=module)
        return qs.order_by("module__name", "semester")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ModuleOfferingWriteSerializer
        return ModuleOfferingSerializer

    def create(self, request, *args, **kwargs):
        ay = request.data.get("academic_year")
        if ay and is_year_locked(int(ay)):
            return year_locked_response()
        write = ModuleOfferingWriteSerializer(data=request.data, context=self.get_serializer_context())
        write.is_valid(raise_exception=True)
        instance = write.save()
        read = ModuleOfferingSerializer(instance, context=self.get_serializer_context())
        return Response(read.data, status=status.HTTP_201_CREATED)


class ModuleOfferingDetailView(RetrieveUpdateDestroyAPIView):
    queryset = ModuleOffering.objects.select_related(
        "module",
        "module__department",
        "academic_year",
    ).all()
    permission_classes = [IsAdminRole]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ModuleOfferingWriteSerializer
        return ModuleOfferingSerializer

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.academic_year.is_locked:
            return year_locked_response()
        partial = kwargs.pop("partial", False)
        write = ModuleOfferingWriteSerializer(
            obj, data=request.data, partial=partial, context=self.get_serializer_context()
        )
        write.is_valid(raise_exception=True)
        instance = write.save()
        read = ModuleOfferingSerializer(instance, context=self.get_serializer_context())
        return Response(read.data)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.academic_year.is_locked:
            return year_locked_response()
        return super().destroy(request, *args, **kwargs)


class TeachingAssignmentListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = TeachingAssignment.objects.select_related(
            "offering",
            "offering__module",
            "offering__module__department",
            "offering__academic_year",
            "academic",
            "academic__department",
        ).all()
        year = self.request.query_params.get("year") or self.request.query_params.get("academic_year")
        dept = self.request.query_params.get("dept") or self.request.query_params.get("department")
        module = self.request.query_params.get("module")
        offering = self.request.query_params.get("offering")
        if year:
            qs = qs.filter(offering__academic_year_id=year)
        if dept:
            qs = qs.filter(offering__module__department_id=dept)
        if module:
            qs = qs.filter(offering__module_id=module)
        if offering:
            qs = qs.filter(offering_id=offering)
        return qs.order_by("offering_id", "academic__full_name")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return TeachingAssignmentWriteSerializer
        return TeachingAssignmentSerializer

    def create(self, request, *args, **kwargs):
        offering_id = request.data.get("offering")
        if offering_id:
            try:
                o = ModuleOffering.objects.select_related("academic_year").get(pk=int(offering_id))
                if o.academic_year.is_locked:
                    return year_locked_response()
            except (ValueError, ModuleOffering.DoesNotExist):
                pass
        write = TeachingAssignmentWriteSerializer(data=request.data, context=self.get_serializer_context())
        write.is_valid(raise_exception=True)
        instance = write.save()
        read = TeachingAssignmentSerializer(instance, context=self.get_serializer_context())
        return Response(read.data, status=status.HTTP_201_CREATED)


class TeachingAssignmentDetailView(RetrieveUpdateDestroyAPIView):
    queryset = TeachingAssignment.objects.select_related(
        "offering",
        "offering__academic_year",
        "academic",
    ).all()
    permission_classes = [IsAdminRole]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return TeachingAssignmentWriteSerializer
        return TeachingAssignmentSerializer

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.offering.academic_year.is_locked:
            return year_locked_response()
        partial = kwargs.pop("partial", False)
        write = TeachingAssignmentWriteSerializer(
            obj, data=request.data, partial=partial, context=self.get_serializer_context()
        )
        write.is_valid(raise_exception=True)
        instance = write.save()
        read = TeachingAssignmentSerializer(instance, context=self.get_serializer_context())
        return Response(read.data)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.offering.academic_year.is_locked:
            return year_locked_response()
        return super().destroy(request, *args, **kwargs)


class AcademicMyModuleAssignmentsView(APIView):
    """Teaching assignments for the logged-in academic only (no peer data)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        year = request.query_params.get("year")
        if not year:
            return Response({"detail": "year is required."}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.role != User.Role.ACADEMIC:
            return Response({"detail": "Academic only."}, status=status.HTTP_403_FORBIDDEN)

        from apps.academics.models import Academic

        try:
            academic = Academic.objects.get(user_id=request.user.id)
        except Academic.DoesNotExist:
            return Response({"detail": "Academic profile not found."}, status=status.HTTP_404_NOT_FOUND)

        qs = (
            TeachingAssignment.objects.filter(
                academic=academic,
                offering__academic_year_id=int(year),
            )
            .select_related(
                "offering",
                "offering__module",
                "offering__module__department",
                "offering__academic_year",
            )
            .order_by("offering__module__name", "offering__semester")
        )

        rows = []
        for a in qs:
            o = a.offering
            m = o.module
            rows.append(
                {
                    "id": a.id,
                    "assigned_hours": str(a.assigned_hours),
                    "offering_id": o.id,
                    "module_id": m.id,
                    "module_code": m.code,
                    "module_name": m.name,
                    "department_name": m.department.name if m.department_id else "",
                    "academic_year_id": o.academic_year_id,
                    "academic_year_label": o.academic_year.label,
                    "semester": o.semester,
                    "offering_required_hours": str(o.required_hours),
                }
            )

        total = assignments_total_for_academic_year(academic, int(year))

        return Response(
            {
                "academic_year_id": int(year),
                "assignments": rows,
                "total_assigned_teaching_hours": str(total),
            }
        )
