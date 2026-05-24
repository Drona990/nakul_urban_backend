from django.db import models
import uuid

class LiveTelemetryNode(models.Model):
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=20, choices=[('customer', 'Customer'), ('technician', 'Technician')])
    latitude = models.FloatField()
    longitude = models.FloatField()
    is_online = models.BooleanField(default=True)
    last_ping_timestamp = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'websocket'
        db_table = 'live_telemetry_nodes'

    def __str__(self):
        return f"{self.role.upper()} Node: {self.user_id} -> Live Status: {self.is_online}"