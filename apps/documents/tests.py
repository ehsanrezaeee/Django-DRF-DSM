from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from apps.accounts.models import User
from .models import Document


class DocumentPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username='admin_user', password='Admin@1234', role='admin'
        )
        self.editor = User.objects.create_user(
            username='editor_user', password='Editor@1234', role='editor'
        )
        self.viewer = User.objects.create_user(
            username='viewer_user', password='Viewer@1234', role='viewer'
        )

    def _auth(self, username, password):
        res = self.client.post(
            reverse('token_obtain_pair'),
            {'username': username, 'password': password},
            format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_viewer_can_list(self):
        self._auth('viewer_user', 'Viewer@1234')
        self.assertEqual(self.client.get('/api/documents/').status_code, status.HTTP_200_OK)

    def test_editor_can_create(self):
        self._auth('editor_user', 'Editor@1234')
        res = self.client.post(
            '/api/documents/', {'title': 'Doc', 'description': 'Test'}, format='multipart'
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_viewer_cannot_create(self):
        self._auth('viewer_user', 'Viewer@1234')
        res = self.client.post(
            '/api/documents/', {'title': 'Doc', 'description': 'Test'}, format='multipart'
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_editor_cannot_delete(self):
        doc = Document.objects.create(title='X', uploaded_by=self.admin)
        self._auth('editor_user', 'Editor@1234')
        self.assertEqual(
            self.client.delete(f'/api/documents/{doc.id}/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_delete(self):
        doc = Document.objects.create(title='X', uploaded_by=self.admin)
        self._auth('admin_user', 'Admin@1234')
        self.assertEqual(
            self.client.delete(f'/api/documents/{doc.id}/').status_code,
            status.HTTP_204_NO_CONTENT,
        )
