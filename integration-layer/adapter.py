import uuid
from datetime import datetime

class MessageAdapter:
    @staticmethod
    def wrap(payload: dict, event_type: str, sender: str) -> dict:
        """
        Wraps a service-specific payload into the Canonical Data Model (CDM) envelope.
        """
        # Ensure a correlation ID is passed forward or created if not present
        correlation_id = payload.get("correlation_id") or str(uuid.uuid4())
        
        # Build standard envelope
        envelope = {
            "header": {
                "message_id": str(uuid.uuid4()),
                "correlation_id": correlation_id,
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "sender": sender
            },
            "payload": {k: v for k, v in payload.items() if k != "correlation_id"}
        }
        return envelope

    @staticmethod
    def unwrap(envelope: dict) -> tuple:
        """
        Unwraps a CDM envelope and returns the header and payload.
        """
        if not isinstance(envelope, dict):
            raise ValueError("Envelope must be a dictionary")
        if "header" not in envelope or "payload" not in envelope:
            raise ValueError("Envelope must contain 'header' and 'payload' keys")
        
        header = envelope["header"]
        payload = envelope["payload"]
        
        # Inject correlation_id back into payload for service convenience
        payload["correlation_id"] = header.get("correlation_id")
        
        return header, payload
