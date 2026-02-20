from rest_framework import serializers
from .models import Document, AuditLog


class DocumentSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.CharField(
        source='uploaded_by.username', read_only=True
    )

    class Meta:
        model = Document
        fields = [
            'id', 'title', 'description', 'file',
            'uploaded_by', 'uploaded_by_username',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'uploaded_by', 'created_at', 'updated_at']


class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['title', 'description', 'file']
    
    # Explicitly configure file field for Swagger multipart upload
    file = serializers.FileField(
        use_url=True,
        required=True,
        allow_empty_file=False,
        allow_null=False,
    )
    
    # Ensure multipart/form-data is used
    def create(self, validated_data):
        # This gets called after file validation
        return super().create(validated_data)


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    document_title = serializers.CharField(source='document.title', read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'username', 'document_title', 'action', 'timestamp', 'details']
