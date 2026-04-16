from rest_framework import serializers
from .models import AcademicYear


class AcademicYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicYear
        fields = ["id", "label", "is_current", "is_locked", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance
        if instance and instance.is_locked and attrs.get("is_locked") is False:
            raise serializers.ValidationError(
                {"is_locked": "Locked academic years cannot be unlocked."}
            )
        return attrs
