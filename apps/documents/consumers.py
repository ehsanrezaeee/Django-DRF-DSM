import json
from channels.generic.websocket import AsyncWebsocketConsumer


class DocumentConsumer(AsyncWebsocketConsumer):
    GROUP_NAME = 'documents'

    async def connect(self):
        await self.channel_layer.group_add(self.GROUP_NAME, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.GROUP_NAME, self.channel_name)

    async def document_notification(self, event):
        """Receive from channel layer and send to WebSocket client."""
        await self.send(text_data=json.dumps({
            'type': event['notification_type'],
            'document_id': event['document_id'],
            'title': event['title'],
            'actor': event['actor'],
        }))
