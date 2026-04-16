"""Clean demo academic users/profiles and normalize them to stable unique logins."""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.academics.models import Academic
from apps.allocations.models import WorkloadAllocation
from apps.modules.models import TeachingAssignment
from apps.users.models import User

DEMO_ACADEMIC_NAMES = [
    "Alex Carter",
    "Jordan Blake",
    "Sam Bennett",
    "Taylor Morgan",
    "Morgan Hayes",
    "Casey Turner",
    "Riley Brooks",
    "Quinn Foster",
    "Avery Collins",
    "Parker Reed",
    "Jamie Sullivan",
    "Cameron Price",
    "Drew Bennett",
    "Harper Ellis",
    "Rowan Mitchell",
    "Skyler Perry",
    "Dakota Griffin",
    "Emerson Bailey",
    "Finley Cooper",
    "Hayden Murphy",
    "Kendall Ross",
    "Logan Ward",
    "Peyton Hughes",
    "Reese Powell",
    "Sydney Barnes",
]


def clean_username(full_name: str) -> str:
    return ".".join(full_name.strip().lower().split())


class Command(BaseCommand):
    help = (
        "Remove zero-data duplicate demo academic users/profiles and normalize the 25 seeded demo academics "
        "to stable unique names and clean usernames."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        removed_users = []
        removed_academics = []

        # Remove zero-data duplicate demo academics created by earlier repair commands.
        extras = Academic.objects.filter(email__startswith="academic.user.").select_related("user")
        for ac in extras:
            if WorkloadAllocation.objects.filter(academic=ac).exists():
                continue
            if TeachingAssignment.objects.filter(academic=ac).exists():
                continue
            linked_user = ac.user if ac.user_id else None
            removed_academics.append((ac.id, ac.full_name))
            ac.delete()
            if linked_user and linked_user.role == User.Role.ACADEMIC:
                removed_users.append(linked_user.username)
                linked_user.delete()

        # Legacy special-case academic1 account is no longer needed for demos; deactivate it safely.
        legacy_user = User.objects.filter(username="academic1").first()
        if legacy_user:
            legacy_user.is_active = False
            legacy_user.save(update_fields=["is_active"])
        legacy_academic = Academic.objects.filter(email="academic1.profile@university.edu").first()
        if legacy_academic:
            legacy_academic.is_active = False
            legacy_academic.save(update_fields=["is_active"])

        # Normalize the 25 primary seeded academics/users by stable email slots.
        normalized = []
        for i, full_name in enumerate(DEMO_ACADEMIC_NAMES, start=1):
            email = f"academic{i}@university.edu"
            ac = Academic.objects.filter(email=email).select_related("user").first()
            if not ac:
                continue
            desired_username = clean_username(full_name)
            if ac.full_name != full_name:
                ac.full_name = full_name
                ac.save(update_fields=["full_name"])

            user = ac.user
            if user is None:
                username = desired_username
                suffix = 1
                while User.objects.filter(username=username).exists():
                    suffix += 1
                    username = f"{desired_username}{suffix}"
                user = User.objects.create(username=username, email=ac.email, role=User.Role.ACADEMIC)
            else:
                username = desired_username
                if not User.objects.filter(username=desired_username).exclude(pk=user.pk).exists():
                    user.username = desired_username
                else:
                    username = user.username
                user.email = ac.email
                user.role = User.Role.ACADEMIC
            user.set_password(user.username + "123")
            user.is_active = True
            user.save()
            if ac.user_id != user.id or not ac.is_active:
                ac.user = user
                ac.is_active = True
                ac.save(update_fields=["user", "is_active"])
            normalized.append((ac.id, ac.full_name, user.username))

        self.stdout.write(self.style.SUCCESS(f"Removed {len(removed_academics)} zero-data duplicate Academic profile(s)."))
        if removed_academics:
            for academic_id, full_name in removed_academics:
                self.stdout.write(f"  deleted Academic #{academic_id}: {full_name}")
        if removed_users:
            self.stdout.write(f"Removed {len(removed_users)} duplicate academic user(s).")
            for username in removed_users:
                self.stdout.write(f"  deleted User: {username}")

        self.stdout.write(self.style.SUCCESS("Normalized seeded demo academics:"))
        for academic_id, full_name, username in normalized:
            self.stdout.write(f"  Academic #{academic_id}: {full_name} -> username {username}")
