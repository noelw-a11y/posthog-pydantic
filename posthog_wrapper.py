"""
Wrapper for PostHog's AsyncOpenAI that adds async context manager support for streaming responses.

This module subclasses PostHog's AsyncOpenAI and wraps the WrappedResponses and WrappedCompletions
classes to ensure streaming responses support the async context manager protocol required by
pydantic-ai and other libraries.
"""

from typing import Any, Dict, List, Optional
from posthog.ai.openai import AsyncOpenAI as PostHogAsyncOpenAI
from posthog.ai.openai.openai_async import (
    WrappedResponses as PostHogWrappedResponses,
    WrappedCompletions as PostHogWrappedCompletions,
    WrappedChat as PostHogWrappedChat,
)
from posthog.client import Client as PostHogClient


class AsyncStreamingResponse:
    """
    Wrapper class that implements the async context manager protocol for streaming responses.
    This allows the wrapped async generator to be used with 'async with' statements,
    which is required by pydantic-ai and other libraries.
    """

    def __init__(self, async_generator):
        self._generator = async_generator

    async def __aenter__(self):
        """Enter the async context manager."""
        # Return self so it can be iterated over
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit the async context manager."""
        # Clean up the generator if needed
        if hasattr(self._generator, 'aclose'):
            try:
                await self._generator.aclose()
            except Exception:
                pass
        return False

    def __aiter__(self):
        """Make the wrapper itself iterable."""
        return self._generator.__aiter__()

    async def __anext__(self):
        """Get the next item from the generator."""
        return await self._generator.__anext__()


class WrappedResponses(PostHogWrappedResponses):
    """
    Wrapper for PostHog's WrappedResponses that adds AsyncStreamingResponse support.
    """

    async def create(
        self,
        posthog_distinct_id: Optional[str] = None,
        posthog_trace_id: Optional[str] = None,
        posthog_properties: Optional[Dict[str, Any]] = None,
        posthog_privacy_mode: bool = False,
        posthog_groups: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        # Call the parent's create method
        response = await super().create(
            posthog_distinct_id=posthog_distinct_id,
            posthog_trace_id=posthog_trace_id,
            posthog_properties=posthog_properties,
            posthog_privacy_mode=posthog_privacy_mode,
            posthog_groups=posthog_groups,
            **kwargs,
        )
        
        # If streaming, check if response needs wrapping
        if kwargs.get("stream", False):
            # Check if response is already an AsyncStreamingResponse (or similar)
            # by checking if it has __aenter__ method
            if not hasattr(response, '__aenter__'):
                # The parent returns an async generator, wrap it
                return AsyncStreamingResponse(response)
        
        return response


class WrappedCompletions(PostHogWrappedCompletions):
    """
    Wrapper for PostHog's WrappedCompletions that adds AsyncStreamingResponse support.
    """

    async def create(
        self,
        posthog_distinct_id: Optional[str] = None,
        posthog_trace_id: Optional[str] = None,
        posthog_properties: Optional[Dict[str, Any]] = None,
        posthog_privacy_mode: bool = False,
        posthog_groups: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        # Call the parent's create method
        response = await super().create(
            posthog_distinct_id=posthog_distinct_id,
            posthog_trace_id=posthog_trace_id,
            posthog_properties=posthog_properties,
            posthog_privacy_mode=posthog_privacy_mode,
            posthog_groups=posthog_groups,
            **kwargs,
        )
        
        # If streaming, check if response needs wrapping
        if kwargs.get("stream", False):
            # Check if response is already an AsyncStreamingResponse (or similar)
            # by checking if it has __aenter__ method
            if not hasattr(response, '__aenter__'):
                # The parent returns an async generator, wrap it
                return AsyncStreamingResponse(response)
        
        return response


class WrappedChat(PostHogWrappedChat):
    """
    Wrapper for PostHog's WrappedChat that uses our WrappedCompletions.
    """

    @property
    def completions(self):
        return WrappedCompletions(self._client, self._original.completions)


class AsyncOpenAI(PostHogAsyncOpenAI):
    """
    Subclass of PostHog's AsyncOpenAI that uses wrapped classes with AsyncStreamingResponse support.
    
    This ensures streaming responses support the async context manager protocol required by
    pydantic-ai and other libraries.
    """

    def __init__(self, posthog_client: Optional[PostHogClient] = None, **kwargs):
        """
        Initialize the AsyncOpenAI client with wrapped classes that support async context managers.
        
        Args:
            posthog_client: If provided, events will be captured via this client instead
                            of the global posthog.
            **kwargs: Any additional keyword args to set on openai (e.g. organization="xxx").
        """
        # Call parent initialization
        super().__init__(posthog_client=posthog_client, **kwargs)
        
        # Replace the wrapped classes with our versions that support AsyncStreamingResponse
        if self._original_chat is not None:
            self.chat = WrappedChat(self, self._original_chat)
        
        if self._original_responses is not None:
            self.responses = WrappedResponses(self, self._original_responses)
