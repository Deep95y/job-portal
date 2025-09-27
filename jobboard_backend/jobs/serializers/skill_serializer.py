from rest_framework import serializers
from ..models import Skill


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'name', 'category', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class SkillCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['name', 'category', 'description']
    
    def validate_name(self, value):
        # Normalize skill name
        value = value.lower().strip()
        
        # Check if skill already exists
        if Skill.objects.filter(name=value).exists():
            raise serializers.ValidationError("Skill with this name already exists")
        
        return value


class SkillSearchSerializer(serializers.Serializer):
    """Serializer for skill search parameters"""
    query = serializers.CharField(required=False, allow_blank=True)
    category = serializers.ChoiceField(choices=Skill.SKILL_CATEGORIES, required=False)
    is_active = serializers.BooleanField(required=False)


class SkillStatsSerializer(serializers.Serializer):
    """Serializer for skill statistics"""
    skill = SkillSerializer(read_only=True)
    job_count = serializers.IntegerField()
    candidate_count = serializers.IntegerField()
    demand_score = serializers.FloatField()
