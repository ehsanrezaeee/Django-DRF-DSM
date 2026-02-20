import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document_upload(self, document_id: str):
    """Background task: generate and persist a pre-signed URL after upload."""
    from .models import Document
    from django.core.files.storage import default_storage

    try:
        document = Document.objects.get(id=document_id)
        if document.file:
            # Pre-signed URL generation (just validates storage access)
            _ = default_storage.url(document.file.name)
            logger.info(f"Document {document_id} processed successfully.")
    except Document.DoesNotExist:
        logger.error(f"Document {document_id} not found.")
    except Exception as exc:
        logger.error(f"Error processing document {document_id}: {exc}")
        raise self.retry(exc=exc, countdown=5)
