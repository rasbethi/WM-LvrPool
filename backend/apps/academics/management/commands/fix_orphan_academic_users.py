"""Backfill Academic profiles for academic-role users that have no linked Academic."""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.academics.models import Academic
from apps.departments.models import Department
from apps.users.models import User


class Command(BaseCommand):
    help = (
        "Create Academic profiles for academic-role users that are not linked to any Academic row. "
        "Safe additive repair: does not change WorkloadAllocation or analytics data."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        default_department = Department.objects.order_by("id").first()
        if default_department is None:
            self.stdout.write(self.style.ERROR("No departments exist. Run seed_workload first."))
            return

        linked_user_ids = set(
            Academic.objects.exclude(user__isnull=True).values_list("user_id", flat=True)
        )
        orphan_users = User.objects.filter(role=User.Role.ACADEMIC).exclude(id__in=linked_user_ids)

        if not orphan_users.exists():
            self.stdout.write("No orphan academic users found.")
            return

        created_count = 0
        for user in orphan_users:
            template = Academic.objects.filter(email=user.email).select_related("department").first() if user.email else None
            department = template.department if template and template.department_id else default_department
            capacity = template.capacity_hours if template else 1500
            is_active = template.is_active if template else True
            full_name = user.username.strip() or f"Academic User {user.id}"

            email = user.email or f"academic.user.{user.id}@university.edu"
            if Academic.objects.filter(email=email).exists():
                email = f"academic.user.{user.id}@university.edu"

            academic = Academic.objects.create(
                user=user,
                full_name=full_name,
                email=email,
                department=department,
                capacity_hours=capacity,
                is_active=is_active,
            )
            created_count += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"Linked user {user.username!r} to Academic #{academic.id} ({academic.full_name})."
                )
            )

        self.stdout.write(self.style.SUCCESS(f"Done. Created {created_count} Academic profile(s)."))
