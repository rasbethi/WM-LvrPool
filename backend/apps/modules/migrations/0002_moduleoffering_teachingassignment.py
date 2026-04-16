# Generated manually for additive module workload planning models

import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("modules", "0001_initial"),
        ("years", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModuleOffering",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("semester", models.CharField(blank=True, default="", help_text="Empty means full-year offering; otherwise e.g. S1, S2.", max_length=50)),
                ("required_hours", models.DecimalField(decimal_places=2, max_digits=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "academic_year",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="module_offerings",
                        to="years.academicyear",
                    ),
                ),
                (
                    "module",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="offerings",
                        to="modules.module",
                    ),
                ),
            ],
            options={
                "db_table": "modules_moduleoffering",
                "ordering": ["academic_year", "module", "semester"],
                "unique_together": {("module", "academic_year", "semester")},
            },
        ),
        migrations.AddConstraint(
            model_name="moduleoffering",
            constraint=models.CheckConstraint(
                check=models.Q(("required_hours__gte", Decimal("0"))),
                name="modules_moduleoffering_required_hours_non_negative",
            ),
        ),
        migrations.CreateModel(
            name="TeachingAssignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("assigned_hours", models.DecimalField(decimal_places=2, max_digits=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "academic",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="teaching_assignments",
                        to="academics.academic",
                    ),
                ),
                (
                    "offering",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="assignments",
                        to="modules.moduleoffering",
                    ),
                ),
            ],
            options={
                "db_table": "modules_teachingassignment",
                "ordering": ["offering", "academic"],
                "unique_together": {("offering", "academic")},
            },
        ),
        migrations.AddConstraint(
            model_name="teachingassignment",
            constraint=models.CheckConstraint(
                check=models.Q(("assigned_hours__gte", Decimal("0"))),
                name="modules_teachingassignment_assigned_hours_non_negative",
            ),
        ),
    ]
