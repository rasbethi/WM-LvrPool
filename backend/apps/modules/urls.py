from django.urls import path
from .views import (
    ModuleListCreateView,
    ModuleDetailView,
    EligibilityListCreateView,
    EligibilityDestroyView,
)
from .module_planning_views import (
    ModuleOfferingListCreateView,
    ModuleOfferingDetailView,
    TeachingAssignmentListCreateView,
    TeachingAssignmentDetailView,
    AcademicMyModuleAssignmentsView,
)

urlpatterns = [
    path("modules", ModuleListCreateView.as_view(), name="module-list"),
    path("modules/<int:pk>", ModuleDetailView.as_view(), name="module-detail"),
    path("eligibility", EligibilityListCreateView.as_view(), name="eligibility-list"),
    path("eligibility/<int:pk>", EligibilityDestroyView.as_view(), name="eligibility-detail"),
    path("module-offerings", ModuleOfferingListCreateView.as_view(), name="module-offering-list"),
    path("module-offerings/<int:pk>", ModuleOfferingDetailView.as_view(), name="module-offering-detail"),
    path("teaching-assignments", TeachingAssignmentListCreateView.as_view(), name="teaching-assignment-list"),
    path("teaching-assignments/<int:pk>", TeachingAssignmentDetailView.as_view(), name="teaching-assignment-detail"),
    path("academic/my-module-assignments", AcademicMyModuleAssignmentsView.as_view(), name="academic-my-module-assignments"),
]
