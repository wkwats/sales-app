from abc import ABC, abstractmethod
from typing import Dict, Any

class PaymentProvider(ABC):
    """Base class for payment providers."""
    
    @abstractmethod
    async def initiate_payment(
        self,
        amount: float,
        currency: str,
        customer_phone: str | None,
        external_ref: str,
        metadata: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """
        Initiate a payment request.
        
        Returns:
            Dict with provider-specific response data
        """
        pass
    
    @abstractmethod
    async def check_status(
        self,
        provider_payment_id: str,
    ) -> Dict[str, Any]:
        """
        Check payment status with provider.
        
        Args:
            provider_payment_id: Provider-specific payment identifier
            
        Returns:
            Dict with status information
        """
        pass
    
    @abstractmethod
    async def handle_webhook(
        self,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Handle webhook callback from provider.
        
        Args:
            payload: Webhook payload from provider
            
        Returns:
            Dict with parsed payment status information
        """
        pass

