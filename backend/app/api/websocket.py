"""WebSocket handler for real-time test progress updates."""

import asyncio
import json
from typing import Any, Optional
from uuid import uuid4

from fastapi import WebSocket, WebSocketDisconnect


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        # Map of test_id -> list of connected WebSockets
        self.test_connections: dict[str, list[WebSocket]] = {}
        # Map of connection_id -> WebSocket for general connections
        self.connections: dict[str, WebSocket] = {}
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()

    async def connect(
        self, websocket: WebSocket, test_id: Optional[str] = None
    ) -> str:
        """
        Accept a WebSocket connection.

        Args:
            websocket: The WebSocket to connect
            test_id: Optional test ID to subscribe to

        Returns:
            Connection ID
        """
        await websocket.accept()
        connection_id = str(uuid4())

        async with self._lock:
            self.connections[connection_id] = websocket

            if test_id:
                if test_id not in self.test_connections:
                    self.test_connections[test_id] = []
                self.test_connections[test_id].append(websocket)

        return connection_id

    async def disconnect(
        self, connection_id: str, test_id: Optional[str] = None
    ) -> None:
        """
        Remove a WebSocket connection.

        Args:
            connection_id: The connection ID to remove
            test_id: Optional test ID the connection was subscribed to
        """
        async with self._lock:
            websocket = self.connections.pop(connection_id, None)

            if test_id and test_id in self.test_connections and websocket:
                try:
                    self.test_connections[test_id].remove(websocket)
                    if not self.test_connections[test_id]:
                        del self.test_connections[test_id]
                except ValueError:
                    pass

    async def subscribe_to_test(
        self, connection_id: str, test_id: str
    ) -> None:
        """
        Subscribe a connection to a specific test's updates.

        Args:
            connection_id: The connection ID
            test_id: The test ID to subscribe to
        """
        async with self._lock:
            websocket = self.connections.get(connection_id)
            if not websocket:
                return

            if test_id not in self.test_connections:
                self.test_connections[test_id] = []
            if websocket not in self.test_connections[test_id]:
                self.test_connections[test_id].append(websocket)

    async def unsubscribe_from_test(
        self, connection_id: str, test_id: str
    ) -> None:
        """
        Unsubscribe a connection from a test's updates.

        Args:
            connection_id: The connection ID
            test_id: The test ID to unsubscribe from
        """
        async with self._lock:
            websocket = self.connections.get(connection_id)
            if not websocket or test_id not in self.test_connections:
                return

            try:
                self.test_connections[test_id].remove(websocket)
                if not self.test_connections[test_id]:
                    del self.test_connections[test_id]
            except ValueError:
                pass

    async def send_to_test(
        self, test_id: str, event: str, data: Optional[dict] = None
    ) -> None:
        """
        Send a message to all connections subscribed to a test.

        Args:
            test_id: The test ID
            event: Event type (e.g., "test.started", "strategy.complete")
            data: Optional event data
        """
        message = json.dumps({
            "event": event,
            "test_id": test_id,
            "data": data or {},
        })

        async with self._lock:
            connections = self.test_connections.get(test_id, []).copy()

        # Send to all subscribed connections
        disconnected = []
        for websocket in connections:
            try:
                await websocket.send_text(message)
            except Exception:
                disconnected.append(websocket)

        # Remove disconnected websockets
        if disconnected:
            async with self._lock:
                for ws in disconnected:
                    if test_id in self.test_connections:
                        try:
                            self.test_connections[test_id].remove(ws)
                        except ValueError:
                            pass

    async def broadcast(self, event: str, data: Optional[dict] = None) -> None:
        """
        Broadcast a message to all connected clients.

        Args:
            event: Event type
            data: Optional event data
        """
        message = json.dumps({
            "event": event,
            "data": data or {},
        })

        async with self._lock:
            connections = list(self.connections.values())

        disconnected = []
        for websocket in connections:
            try:
                await websocket.send_text(message)
            except Exception:
                disconnected.append(websocket)

        # Clean up disconnected
        if disconnected:
            async with self._lock:
                for conn_id, ws in list(self.connections.items()):
                    if ws in disconnected:
                        del self.connections[conn_id]


# Global connection manager instance
manager = ConnectionManager()


def get_progress_callback(test_id: str):
    """
    Create a progress callback for the orchestrator.

    This callback sends WebSocket events when strategies complete.

    Args:
        test_id: The test ID to send events for

    Returns:
        Async callback function
    """
    async def callback(
        event: str, tid: str, data: Optional[dict] = None
    ) -> None:
        await manager.send_to_test(tid, event, data)

    return callback


async def handle_websocket(websocket: WebSocket) -> None:
    """
    Handle a WebSocket connection for test progress updates.

    Protocol:
    - Client sends: {"action": "subscribe", "test_id": "xxx"}
    - Client sends: {"action": "unsubscribe", "test_id": "xxx"}
    - Server sends: {"event": "test.started", "test_id": "xxx", "data": {...}}
    - Server sends: {"event": "strategy.complete", "test_id": "xxx", "data": {...}}
    - Server sends: {"event": "test.complete", "test_id": "xxx", "data": {...}}
    - Server sends: {"event": "test.error", "test_id": "xxx", "data": {...}}

    Args:
        websocket: The WebSocket connection
    """
    connection_id = await manager.connect(websocket)
    subscribed_tests: set[str] = set()

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
                action = message.get("action")
                test_id = message.get("test_id")

                if action == "subscribe" and test_id:
                    await manager.subscribe_to_test(connection_id, test_id)
                    subscribed_tests.add(test_id)
                    await websocket.send_text(json.dumps({
                        "event": "subscribed",
                        "test_id": test_id,
                    }))

                elif action == "unsubscribe" and test_id:
                    await manager.unsubscribe_from_test(connection_id, test_id)
                    subscribed_tests.discard(test_id)
                    await websocket.send_text(json.dumps({
                        "event": "unsubscribed",
                        "test_id": test_id,
                    }))

                elif action == "ping":
                    await websocket.send_text(json.dumps({"event": "pong"}))

            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "event": "error",
                    "message": "Invalid JSON",
                }))

    except WebSocketDisconnect:
        # Clean up subscriptions
        for test_id in subscribed_tests:
            await manager.unsubscribe_from_test(connection_id, test_id)
        await manager.disconnect(connection_id)
