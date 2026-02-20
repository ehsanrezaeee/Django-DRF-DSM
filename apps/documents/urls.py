from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DocumentViewSet, AuditLogViewSet

router = DefaultRouter()
router.register(r'documents', DocumentViewSet, basename='document')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

urlpatterns = [path('', include(router.urls))]
