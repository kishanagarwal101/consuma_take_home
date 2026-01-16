import logging
import httpx
import time
from typing import Dict, Any, Optional

from app.utils.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ExecutorService:
    """Service for executing HTTP requests to targets."""
    
    def __init__(self):
        """Initialize the executor service."""
        pass
    
    async def execute_request(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        body: Optional[Any] = None,
    ):
        """Execute an HTTP request to a target.
        
        Args:
            url: Target URL
            method: HTTP method
            headers: HTTP headers
            body: Request body
            
        Returns:
            Dict containing request metadata and response information
        """
        headers = headers or {}
        start_time = time.time()
        error_type = None
        status_code = None
        response_size = 0
        
        # Create a fresh client for each request to avoid event loop issues
        async with httpx.AsyncClient(timeout=settings.DEFAULT_TIMEOUT) as client:
            try:
                # Execute the request
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=body if body else None,
                )
            
                # Capture response metadata
                status_code = response.status_code
                response_size = len(response.content)
                
            except httpx.TimeoutException:
                error_type = "timeout"
            except httpx.ConnectError:
                error_type = "connection"
            except httpx.NetworkError:
                error_type = "dns"
            except httpx.HTTPStatusError as e:
                # Handle HTTP status errors (4xx, 5xx)
                status_code = e.response.status_code
                response_size = len(e.response.content)
            except Exception as e:
                error_type = "unknown"
                logger.exception(f"Error executing request to {url}: {e}")
        
        # Calculate request duration
        duration = time.time() - start_time
        
        # Determine error classification
        if not error_type:
            if 400 <= status_code < 500:
                error_type = "4xx"
            elif 500 <= status_code < 600:
                error_type = "5xx"
        
        # Return execution metadata
        return {
            "timestamp": start_time,
            "duration": duration,
            "status_code": status_code,
            "response_size": response_size,
            "error_type": error_type,
            "success": status_code is not None and 200 <= status_code < 300,
        }
    
    async def close(self):
        """Close the HTTP client (no-op since we use context managers)."""
        pass


# Create a singleton instance
executor_service = ExecutorService()