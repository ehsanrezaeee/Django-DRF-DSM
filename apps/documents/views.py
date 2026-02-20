from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema  # ✅ For file upload UI
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from .models import Document, AuditLog
from .serializers import DocumentSerializer, DocumentUploadSerializer, AuditLogSerializer
from .filters import DocumentFilter
from .permissions import IsAdminRole, IsEditorOrAdmin, IsAnyAuthenticatedRole
from .tasks import process_document_upload


def _log(user, document, action, details=''):
    """Bonus: Audit Logging"""
    AuditLog.objects.create(user=user, document=document, action=action, details=details)


def _notify(notification_type: str, document: Document):
    """Bonus: Django Channels WebSocket notifications"""
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        'documents',
        {
            'type': 'document_notification',
            'notification_type': notification_type,
            'document_id': str(document.id),
            'title': document.title,
            'actor': document.uploaded_by.username,
        },
    )


class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.select_related('uploaded_by').all()
    filterset_class = DocumentFilter
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'title']

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DocumentUploadSerializer
        return DocumentSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            perms = [permissions.IsAuthenticated, IsAnyAuthenticatedRole]
        elif self.action == 'destroy':
            perms = [permissions.IsAuthenticated, IsAdminRole]
        else:
            perms = [permissions.IsAuthenticated, IsEditorOrAdmin]
        return [p() for p in perms]

    @extend_schema(
        request=DocumentUploadSerializer,
        responses={201: DocumentSerializer},
        operation_id='document_create',
        description='Upload document (multipart/form-data)',
        tags=['Documents'],
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        """Set uploaded_by and trigger bonuses"""
        serializer.save(uploaded_by=self.request.user)
        document = serializer.instance
        _log(self.request.user, document, AuditLog.Action.CREATE)
        process_document_upload.delay(str(document.id))
        _notify('created', document)

    def perform_update(self, serializer):
        document = serializer.save()
        _log(self.request.user, document, AuditLog.Action.UPDATE)
        _notify('updated', document)

    def perform_destroy(self, instance):
        _log(self.request.user, instance, AuditLog.Action.DELETE)
        instance.delete()

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        _log(request.user, instance, AuditLog.Action.READ)
        return Response(self.get_serializer(instance).data)

    """
    Document CRUD with RBAC, MinIO storage, background tasks, audit logs, and WebSocket notifications.
    """
    queryset = Document.objects.select_related('uploaded_by').all()
    filterset_class = DocumentFilter
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'title']

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DocumentUploadSerializer
        return DocumentSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            perms = [permissions.IsAuthenticated, IsAnyAuthenticatedRole]
        elif self.action == 'destroy':
            perms = [permissions.IsAuthenticated, IsAdminRole]
        else:
            perms = [permissions.IsAuthenticated, IsEditorOrAdmin]
        return [p() for p in perms]

    @extend_schema(
        request=DocumentUploadSerializer,
        responses={201: DocumentSerializer},
        operation_id='document_create',
        description='Upload document (multipart/form-data)',
        tags=['Documents'],
    )
    def create(self, request, *args, **kwargs):
        """Fixed: Explicitly set uploaded_by before saving"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # ✅ CRITICAL: Set uploaded_by BEFORE saving
        self.perform_create(serializer)
        
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @extend_schema(
        request=DocumentUploadSerializer,
        responses={200: DocumentSerializer},
        operation_id='document_update',
        description='Update document (multipart/form-data)',
        tags=['Documents'],
    )
    def update(self, request, *args, **kwargs):
        document = super().update(request, *args, **kwargs)
        _log(request.user, document, AuditLog.Action.UPDATE)
        _notify('updated', document)
        return document

    @extend_schema(
        request=DocumentUploadSerializer,
        responses={200: DocumentSerializer},
        operation_id='document_partial_update',
        description='Partial update document (multipart/form-data)',
        tags=['Documents'],
    )
    def partial_update(self, request, *args, **kwargs):
        document = super().partial_update(request, *args, **kwargs)
        _log(request.user, document, AuditLog.Action.UPDATE, 'Partial update')
        return document

    def perform_destroy(self, instance):
        _log(self.request.user, instance, AuditLog.Action.DELETE)

    def retrieve(self, request, *args, **kwargs):
        """Log reads for audit trail"""
        instance = self.get_object()
        _log(request.user, instance, AuditLog.Action.READ)
        return Response(self.get_serializer(instance).data)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin-only audit log access (Bonus feature)"""
    queryset = AuditLog.objects.select_related('user', 'document').all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    @extend_schema(
        operation_id='audit_logs_list',
        description='Admin-only: View all audit logs',
        tags=['Admin'],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
