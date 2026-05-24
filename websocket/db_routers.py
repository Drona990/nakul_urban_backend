class GeoTrackingDatabaseRouter:
    """
    Routes real-time spatial telemetry data payloads 
    strictly onto their own dedicated telemetry engine database.
    """
    route_app_labels = {'websocket'}

    def db_for_read(self, model, **hints):
        if model._meta.app_label in self.route_app_labels:
            return 'geo_spatial_db'
        return 'default'

    def db_for_write(self, model, **hints):
        if model._meta.app_label in self.route_app_labels:
            return 'geo_spatial_db'
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        if obj1._meta.app_label in self.route_app_labels or obj2._meta.app_label in self.route_app_labels:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label in self.route_app_labels:
            return db == 'geo_spatial_db'
        return db == 'default'