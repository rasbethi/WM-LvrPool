import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum

from apps.users.models import User
from apps.departments.models import Department
from apps.academics.models import Academic
from apps.modules.models import Module, Eligibility, ModuleOffering, TeachingAssignment
from apps.years.models import AcademicYear
from apps.allocations.models import WorkloadAllocation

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
    help = "Seed workload data: 25 academics, 4 depts, 4 years, allocations. Admin: admin/admin123. Each academic gets login: username = full name, password = full name + 123."

    @transaction.atomic
    def handle(self, *args, **options):
        # Admin user
        admin_user, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "role": User.Role.ADMIN, "is_staff": True, "is_superuser": True},
        )
        if not admin_user.check_password("admin123"):
            admin_user.set_password("admin123")
            admin_user.save()

        # Departments
        dept_names = [
            ("Computer Science", "CS"),
            ("Mathematics", "MATH"),
            ("Engineering", "ENG"),
            ("Business", "BUS"),
        ]
        departments = []
        for name, code in dept_names:
            d, _ = Department.objects.get_or_create(name=name, defaults={"code": code})
            departments.append(d)

        # Academic years
        year_labels = ["2022/23", "2023/24", "2024/25", "2025/26"]
        years = []
        for i, label in enumerate(year_labels):
            y, _ = AcademicYear.objects.get_or_create(
                label=label,
                defaults={"is_current": i == len(year_labels) - 1, "is_locked": label == "2022/23"},
            )
            years.append(y)

        # Academics (25): fixed unique demo roster for stable clean usernames/logins.
        academics = []
        for i in range(25):
            full_name = DEMO_ACADEMIC_NAMES[i]
            email = f"academic{i+1}@university.edu"
            cap = random.choice([1400, 1500, 1600])
            ac, _ = Academic.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": full_name,
                    "user": None,
                    "department": random.choice(departments),
                    "capacity_hours": cap,
                    "is_active": True,
                },
            )
            updates = []
            if ac.full_name != full_name:
                ac.full_name = full_name
                updates.append("full_name")
            if not ac.is_active:
                ac.is_active = True
                updates.append("is_active")
            if updates:
                ac.save(update_fields=updates)
            academics.append(ac)

        # Create/reuse a login for each academic: stable clean username = lowercase dotted full name.
        for ac in academics:
            desired_username = clean_username(ac.full_name)
            if ac.user_id:
                user = ac.user
                username = desired_username
            else:
                username = desired_username
                suffix = 1
                while User.objects.filter(username=username).exclude(pk=ac.user_id).exists():
                    suffix += 1
                    username = f"{desired_username}{suffix}"
                user, _ = User.objects.get_or_create(
                    username=username,
                    defaults={"email": ac.email, "role": User.Role.ACADEMIC},
                )
            if user.username != desired_username and not User.objects.filter(username=desired_username).exclude(pk=user.pk).exists():
                user.username = desired_username
                username = desired_username
            user.email = ac.email
            user.role = User.Role.ACADEMIC
            user.set_password(username + "123")
            user.save()
            ac.user = user
            ac.save(update_fields=["user"])

        # Ensure a stable demo academic login exists and is linked to an Academic profile.
        # This preserves backward compatibility for users who log in with username "academic1".
        academic1_user, _ = User.objects.get_or_create(
            username="academic1",
            defaults={"email": "academic1@university.edu", "role": User.Role.ACADEMIC},
        )
        if academic1_user.role != User.Role.ACADEMIC:
            academic1_user.role = User.Role.ACADEMIC
        if not academic1_user.email:
            academic1_user.email = "academic1@university.edu"
        if not academic1_user.check_password("academic123"):
            academic1_user.set_password("academic123")
        academic1_user.save()

        # Keep this profile separate from the 25 random academics so existing seed behavior remains intact.
        academic1_profile, _ = Academic.objects.get_or_create(
            email="academic1.profile@university.edu",
            defaults={
                "full_name": "Academic One",
                "user": academic1_user,
                "department": departments[0],
                "capacity_hours": 1500,
                "is_active": True,
            },
        )
        if academic1_profile.user_id != academic1_user.id:
            academic1_profile.user = academic1_user
            if not academic1_profile.department_id:
                academic1_profile.department = departments[0]
            if not academic1_profile.is_active:
                academic1_profile.is_active = True
            academic1_profile.save(update_fields=["user", "department", "is_active"])

        # Modules per department
        modules = []
        for d in departments:
            for j in range(4):
                code = f"{d.code}0{j+1}"
                name = f"{d.name} Module {j+1}"
                m, _ = Module.objects.get_or_create(
                    code=code,
                    defaults={"name": name, "department": d, "credit_hours": 15, "is_active": True},
                )
                modules.append(m)

        # Eligibility: random academic-module pairs
        for _ in range(40):
            ac = random.choice(academics)
            mod = random.choice(modules)
            if mod.department_id == ac.department_id:
                Eligibility.objects.get_or_create(academic=ac, module=mod)

        # Allocations: random hours, some overload/underload
        for ac in academics:
            for yr in years:
                teaching = Decimal(random.randint(200, 700))
                research = Decimal(random.randint(200, 600))
                admin = Decimal(random.randint(50, 300))
                # Force a few overload/underload
                if ac.id % 7 == 0 and yr.id == years[-1].id:
                    teaching += Decimal(400)
                if ac.id % 11 == 0 and yr.id == years[-1].id:
                    teaching = Decimal(100)
                    research = Decimal(100)
                WorkloadAllocation.objects.get_or_create(
                    academic=ac,
                    academic_year=yr,
                    defaults={
                        "teaching_hours": teaching,
                        "research_hours": research,
                        "admin_hours": admin,
                        "notes": "",
                    },
                )

        # Ensure academic1 has seeded workload data for all seeded years.
        for yr in years:
            WorkloadAllocation.objects.get_or_create(
                academic=academic1_profile,
                academic_year=yr,
                defaults={
                    "teaching_hours": Decimal(random.randint(200, 700)),
                    "research_hours": Decimal(random.randint(200, 600)),
                    "admin_hours": Decimal(random.randint(50, 300)),
                    "notes": "Seeded profile for academic1 login",
                },
            )

        # Module planning demo data (additive; does not modify workload allocations)
        planning_years = years[-2:] if len(years) >= 2 else years
        demo_modules = modules[: min(8, len(modules))]

        for yr in planning_years:
            for mod in demo_modules:
                required = Decimal(random.randint(300, 1000))
                offering, _ = ModuleOffering.objects.get_or_create(
                    module=mod,
                    academic_year=yr,
                    semester="",
                    defaults={"required_hours": required},
                )

                eligible_ids = list(
                    Eligibility.objects.filter(module=mod, academic__is_active=True)
                    .values_list("academic_id", flat=True)
                    .distinct()
                )
                if not eligible_ids:
                    continue

                random.shuffle(eligible_ids)
                assignee_count = min(random.randint(2, 3), len(eligible_ids))
                selected_ids = eligible_ids[:assignee_count]

                existing_assigned = (
                    TeachingAssignment.objects.filter(offering=offering).aggregate(s=Sum("assigned_hours"))["s"]
                    or Decimal("0")
                )
                available = offering.required_hours - existing_assigned
                if available <= 0:
                    continue

                # Keep some unfilled hours for demo; never exceed offering.required_hours.
                pct = Decimal(random.randint(70, 95)) / Decimal("100")
                target_total = (offering.required_hours * pct).quantize(Decimal("0.01"))
                if target_total > available:
                    target_total = available
                if target_total <= 0:
                    continue

                weights = [random.randint(1, 5) for _ in selected_ids]
                weight_sum = sum(weights)
                assigned_parts = []
                consumed = Decimal("0")
                for i, w in enumerate(weights):
                    if i == len(weights) - 1:
                        part = target_total - consumed
                    else:
                        part = (target_total * Decimal(w) / Decimal(weight_sum)).quantize(Decimal("0.01"))
                        consumed += part
                    assigned_parts.append(max(part, Decimal("0")))

                for academic_id, hrs in zip(selected_ids, assigned_parts):
                    if hrs <= 0:
                        continue
                    TeachingAssignment.objects.get_or_create(
                        offering=offering,
                        academic_id=academic_id,
                        defaults={"assigned_hours": hrs},
                    )

        self.stdout.write(
            self.style.SUCCESS(
                "Seed complete. Admin: admin/admin123. Academics: login with full name as username, password = name + 123 (e.g. Alex Wilson / Alex Wilson123)."
            )
        )
