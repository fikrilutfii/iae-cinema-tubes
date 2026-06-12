from integration_layer.transformer import JSONToXMLTransformer

class TicketXMLTransformer:
    @staticmethod
    def to_eticket_xml(payment_success_payload: dict) -> str:
        """
        Transforms a payment.success JSON payload into a structured e-ticket XML.
        """
        # Build canonical e-ticket structure
        email_clean = payment_success_payload.get("customer_name", "customer").lower().replace(" ", "_")
        
        ticket_data = {
            "ticket_id": payment_success_payload.get("payment_id"),
            "booking_reference": payment_success_payload.get("booking_id"),
            "customer": {
                "name": payment_success_payload.get("customer_name"),
                "email": f"{email_clean}@example.com"
            },
            "show": {
                "movie_title": payment_success_payload.get("movie_title"),
                "showtime": payment_success_payload.get("showtime"),
                "studio": payment_success_payload.get("studio")
            },
            "seats": payment_success_payload.get("seat_number"),
            "payment": {
                "amount_paid": payment_success_payload.get("amount"),
                "currency": "IDR",
                "status": "PAID"
            }
        }
        
        # Invoke shared translator
        return JSONToXMLTransformer.transform("eticket", ticket_data)
