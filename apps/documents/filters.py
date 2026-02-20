import django_filters
from .models import Document


class DocumentFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains')
    uploader = django_filters.CharFilter(
        field_name='uploaded_by__username', lookup_expr='icontains'
    )
    created_after = django_filters.DateTimeFilter(
        field_name='created_at', lookup_expr='gte'
    )
    created_before = django_filters.DateTimeFilter(
        field_name='created_at', lookup_expr='lte'
    )

    class Meta:
        model = Document
        fields = ['title', 'uploader', 'created_after', 'created_before']
