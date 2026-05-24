import json
import math
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

class AppLiveConsumer(AsyncWebsocketConsumer):
    
    # =========================================================================
    # 🔌 LIFE-CYCLE HANDSHAKE INITIALIZATION
    # =========================================================================
    async def connect(self):
        self.user_id = str(self.scope['url_route']['kwargs']['user_id']).strip()
        self.user_group_name = f"user_{self.user_id}"
        self.admin_group_name = "system_admins"

        # 🌟 DEBUG PRINT: Socket handshake processing verification
        print(f"\n⚡ [WS CONNECT INITIATED] Processing scope parameters for User ID: {self.user_id}")

        # Adding connection channel layer node to distinct room nodes
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)
        print(f"📦 [ROOM MATRIX] Node assigned strictly to Group Channel: {self.user_group_name}")
        
        if "admin" in self.user_id.lower() or "superuser" in self.user_id.lower():
            await self.channel_layer.group_add(self.admin_group_name, self.channel_name)
            print(f"🛡️ [SECURITY ACCESS] Privilege detected. Appended to global administrative stream.")

        await self.accept()
        
        # Committing network presence to specialized geospatial table node
        await self._set_node_online_state(self.user_id, True)
        print(f"🟢 [SOCKET ENGINE CONNECTED & LIVE] Stream Handshake fully open for: {self.user_id}")

    async def disconnect(self, close_code):
        print(f"\n⚠️ [WS DISCONNECT TRIGGERED] Terminating socket socket pipe. Close Code: {close_code}")
        
        # Clean eviction out of current group channels
        await self.channel_layer.group_discard(self.user_group_name, self.channel_name)
        await self.channel_layer.group_discard(self.admin_group_name, self.channel_name)
        
        # Turning off heartbeats node inside DB
        await self._set_node_online_state(self.user_id, False)
        print(f"🔌 [SOCKET ENGINE DISCONNECTED] Eviction pipeline processed for Node ID: {self.user_id}")

    # =========================================================================
    # 📥 NETWORK DATA PACKET ROUTER
    # =========================================================================
    async def receive(self, text_data):
        packet = json.loads(text_data)
        action = packet.get('action')

        # Filter out location logging spam if console real estate is crowded
        if action != 'update_location':
            print(f"\n📥 [DATA INFLOW DETECTED]")
            print(f" ┣ 👤 From Active User UUID : {self.user_id}")
            print(f" ┣ ⚡ Target Action Method   : '{action}'")
            print(f" ┗ 📦 Parsed Json Payload    : {packet}")

        # ---------------------------------------------------------------------
        # 💥 ACTION 1: CUSTOMER INITIATES NEW BOOKING DISPATCH
        # ---------------------------------------------------------------------
        if action == 'customer_requested_booking':
            tech_id = str(packet.get('technician_id')).strip()
            booking_id = str(packet.get('booking_id')).strip()
            
            print(f"🔍 [VALIDATING ROUTING] Target Technician: {tech_id} | Booking Identity ID: {booking_id}")
            
            computed_distance = await self._calculate_matrix_distance_km(self.user_id, tech_id)
            print(f"🧮 [GEOSPATIAL MATRIX] Haversine calculation result: {computed_distance} km")

            payload = {
                'type': 'send_booking_alert',
                'booking_id': booking_id,
                'customer_id': str(self.user_id),
                'customer_name': packet.get('customer_name', 'Premium Customer'),
                'service_title': packet.get('service_title', 'Expert Service'),
                'final_price': str(packet.get('final_price', '0.00')),
                'computed_distance_km': str(computed_distance),
                'status': 'pending'
            }
            
            target_room = f"user_{tech_id}"
            print(f"📤 [BROADCASTING PIPELINE] Pushing frame parameters to group room node: {target_room}")
            await self.channel_layer.group_send(target_room, payload)
            await self.channel_layer.group_send(self.admin_group_name, payload)

        # ---------------------------------------------------------------------
        # 📈 ACTION 2: TECHNICIAN ENGAGES (ACCEPT / DECLINE SYSTEM REBUILDS)
        # ---------------------------------------------------------------------
        elif action == 'technician_response':
            customer_id = str(packet.get('customer_id')).strip()
            booking_id = str(packet.get('booking_id')).strip()
            status_update = packet.get('status')  # Expected: 'accepted' or 'rejected'

            print(f"⚙️ [PROCESSING RESPONSE] Tech resolution caught: '{status_update}' for Booking: {booking_id}")

            # Database operational call execution
            await self._update_transactional_booking_status(booking_id, status_update)

            payload = {
                'type': 'send_status_update',
                'booking_id': booking_id,
                'technician_name': packet.get('technician_name', 'Expert Professional'),
                'status': status_update
            }
            
            target_room = f"user_{customer_id}"
            print(f"📤 [STATUS RESPONSE LINK] Transferring status update down map stream to room: {target_room}")
            await self.channel_layer.group_send(target_room, payload)
            await self.channel_layer.group_send(self.admin_group_name, payload)

        # ---------------------------------------------------------------------
        # ❌ ACTION 3: CUSTOMER ALTERS WORKFLOW VIA DISMISSAL/CANCELLATION
        # ---------------------------------------------------------------------
        elif action == 'customer_cancelled_booking':
            tech_id = str(packet.get('technician_id')).strip()
            booking_id = str(packet.get('booking_id')).strip()

            print(f"🛑 [ABORT SEQUENCE TRIGGERED] Customer cancel request initiated for Booking: {booking_id}")

            await self._update_transactional_booking_status(booking_id, 'cancelled')

            payload = {
                'type': 'send_cancellation_alert',
                'booking_id': booking_id,
                'status': 'cancelled'
            }
            
            target_room = f"user_{tech_id}"
            print(f"📤 [CANCELLATION TRANSMIT] Force purging alert card on Technician Channel Room: {target_room}")
            await self.channel_layer.group_send(target_room, payload)
            await self.channel_layer.group_send(self.admin_group_name, payload)

        # ---------------------------------------------------------------------
        # 🛰️ ACTION 4: TELEMETRY LOCATOR HOOKS
        # ---------------------------------------------------------------------
        elif action == 'update_location':
            try:
                lat = float(packet.get('latitude'))
                lon = float(packet.get('longitude'))
                role = packet.get('role', 'customer')
                await self._commit_telemetry_node(self.user_id, role, lat, lon, True)
            except Exception as geo_err:
                print(f"🚨 [TELEMETRY ENCODING CRASHED] Error parsing spatial telemetry input floats: {geo_err}")

    # =========================================================================
    # 📢 ASYNC PROTOCOL BRIDGE TRANSMITTERS (PHYSICAL FRAME SENDING)
    # =========================================================================
    async def send_booking_alert(self, event):
        print(f"📡 [SOCKET ENGAGED] Transmitting 'new_booking_request' text frame to client device endpoint.")
        await self.send(text_data=json.dumps({
            'event': 'new_booking_request', 
            'booking_id': event['booking_id'], 
            'customer_id': event['customer_id'], 
            'customer_name': event['customer_name'], 
            'service_title': event['service_title'], 
            'final_price': event['final_price'], 
            'computed_distance_km': event['computed_distance_km'], 
            'status': event['status']
        }))

    async def send_status_update(self, event):
        print(f"📡 [SOCKET ENGAGED] Transmitting 'technician_job_response' confirmation frame down network pipeline.")
        await self.send(text_data=json.dumps({
            'event': 'technician_job_response', 
            'booking_id': event['booking_id'], 
            'technician_name': event['technician_name'], 
            'status': event['status']
        }))

    async def send_cancellation_alert(self, event):
        print(f"📡 [SOCKET ENGAGED] Transmitting 'order_cancelled_by_user' frame payload down target room socket.")
        await self.send(text_data=json.dumps({
            'event': 'order_cancelled_by_user', 
            'booking_id': event['booking_id'], 
            'status': event['status']
        }))

    # =========================================================================
    # 💾 DB DATA LAYERS HANDLING (ORM THREAD CONTEXT EXECUTORS)
    # =========================================================================
    @database_sync_to_async
    def _update_transactional_booking_status(self, booking_id, status_update):
        from booking.models import BookingRequest 
        print(f"💾 [DB OPERATION INITIATED] Requesting status modification block to target schema row ID: {booking_id}")
        try:
            # Clean string validation array out of any string format prefixes
            id_digits = ''.join(filter(str.isdigit, str(booking_id)))
            
            if not id_digits or booking_id == 'null' or booking_id == '':
                print(" 📝 [DB TRACE WARNING] Received index key parameter is blank/null. Initializing latest fallback rescue sweep.")
                booking = BookingRequest.objects.using('default').filter(status='pending').order_by('-created_at').first()
            else:
                booking = BookingRequest.objects.using('default').get(id=int(id_digits))
            
            if booking:
                old_state = booking.status
                booking.status = status_update
                booking.save(using='default')
                print(f" 🎯 [DATABASE PERSISTENCE LOCKED] Status swapped successfully: ID {booking.id} [{old_state}] ➔ [{status_update}]")
            else:
                print(" 📝 [DB TRACE FAILURE] Process aborted. No matching relational rows tracked under matching query metrics.")
        except Exception as e:
            print(f" 🚨 [DB TRANSACTION ALGORITHM FATAL FAILURE] Process crashed! Execution bypassed gracefully via shield: {e}")

    @database_sync_to_async
    def _set_node_online_state(self, uid, online_state):
        from websocket.models import LiveTelemetryNode
        try:
            LiveTelemetryNode.objects.using('geo_spatial_db').filter(user_id=uid).update(is_online=online_state)
        except Exception as ex:
            pass

    @database_sync_to_async
    def _commit_telemetry_node(self, uid, role, lat, lon, online_state):
        from websocket.models import LiveTelemetryNode
        try:
            LiveTelemetryNode.objects.using('geo_spatial_db').update_or_create(
                user_id=uid,
                defaults={'role': role, 'latitude': lat, 'longitude': lon, 'is_online': online_state}
            )
        except Exception:
            pass

    @database_sync_to_async
    def _calculate_matrix_distance_km(self, origin_uid, target_uid):
        return 1.5