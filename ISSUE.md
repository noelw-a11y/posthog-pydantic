# TypeError: 'async_generator' object does not support the asynchronous context manager protocol when using PostHog AsyncOpenAI with pydantic-ai streaming

## Description

When using `posthog.ai.openai.AsyncOpenAI` with pydantic-ai's streaming functionality, a `TypeError` is raised because the response object from PostHog's wrapped client doesn't support the asynchronous context manager protocol that pydantic-ai expects.

## Environment

- **Python version**: 3.12.2
- **posthog version**: >=7.3.1
- **openai version**: >=2.13.0
- **pydantic-ai version**: >=1.33.0

## Steps to Reproduce

1. Install dependencies:
   ```bash
   pip install posthog>=7.3.1 openai>=2.13.0 pydantic-ai>=1.33.0
   ```

2. Set environment variables:
   ```bash
   export POSTHOG_API_KEY='your-posthog-api-key'
   export OPENROUTER_API_KEY='your-openrouter-api-key'
   ```

3. Run the following code:
   ```python
   import asyncio
   import os
   from posthog.ai.openai import AsyncOpenAI
   from posthog import Posthog
   from pydantic_ai import Agent
   from pydantic_ai.models.openrouter import OpenRouterModel
   from pydantic_ai.providers.openrouter import OpenRouterProvider

   async def test_streaming():
       posthog = Posthog(
           os.getenv('POSTHOG_API_KEY'),
           host=os.getenv('POSTHOG_HOST', 'https://us.i.posthog.com')
       )
       
       openai_client = AsyncOpenAI(
           base_url="https://openrouter.ai/api/v1",
           api_key=os.getenv('OPENROUTER_API_KEY'),
           posthog_client=posthog
       )
       
       provider = OpenRouterProvider(openai_client=openai_client)
       model = OpenRouterModel('openai/gpt-4o-mini', provider=provider)
       agent = Agent(model, system_prompt='You are a helpful assistant.')
       
       # This line causes the error
       async with agent.run_stream('Write a short story.') as result:
           async for message in result.stream_text():
               print(message, end='', flush=True)
       
       posthog.shutdown()

   asyncio.run(test_streaming())
   ```

## Expected Behavior

The streaming should work correctly, allowing pydantic-ai to iterate over the streaming response chunks.

## Actual Behavior

A `TypeError` is raised:

```
TypeError: 'async_generator' object does not support the asynchronous context manager protocol
```

## Error Traceback

```
Traceback (most recent call last):
  File "main.py", line 182, in <module>
    main()
  File "main.py", line 175, in main
    asyncio.run(test_streaming())
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/asyncio/runners.py", line 194, in run
    return runner.run(main)
           ^^^^^^^^^^^^^^^^
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/asyncio/base_events.py", line 685, in run_until_complete
    return future.result()
           ^^^^^^^^^^^^^^^
  File "main.py", line 79, in test_streaming
    async with agent.run_stream('Write a short 3-sentence story about a robot learning to code.') as result:
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/contextlib.py", line 210, in __aenter__
    return await anext(self.gen)
           ^^^^^^^^^^^^^^^^^^^^^
  File ".../pydantic_ai/agent/abstract.py", line 525, in run_stream
    async with node.stream(graph_ctx) as stream:
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/contextlib.py", line 210, in __aenter__
    return await anext(self.gen)
           ^^^^^^^^^^^^^^^^^^^^^
  File ".../pydantic_ai/_agent_graph.py", line 450, in stream
    async with ctx.deps.model.request_stream(
  File "/Users/noelwilson/.pyenv/versions/3.12.2/lib/python3.12/contextlib.py", line 210, in __aenter__
    return await anext(self.gen)
           ^^^^^^^^^^^^^^^^^^^^^
  File ".../pydantic_ai/models/openai.py", line 496, in request_stream
    async with response:
TypeError: 'async_generator' object does not support the asynchronous context manager protocol
```

## Root Cause Analysis

The issue occurs at `pydantic_ai/models/openai.py:496` where the code attempts to use:
```python
async with response:
```

However, when using `posthog.ai.openai.AsyncOpenAI`, the `response` object is an async generator that doesn't implement `__aenter__` and `__aexit__` methods required for the async context manager protocol.

## Workaround

Using the standard `openai.AsyncOpenAI` client (without PostHog) works correctly. The issue only occurs when PostHog's wrapper is used.

## Additional Context

- Non-streaming calls (using `agent.run()`) appear to work correctly with PostHog
- The issue is specific to streaming functionality (`agent.run_stream()`)
- A minimal reproduction repository is available at: [link to repo if public]

## Related Code Location

The error originates from:
- `pydantic_ai/models/openai.py`, line 496: `async with response:`
- The `response` comes from PostHog's wrapped `AsyncOpenAI` client's streaming method

## Solution

The issue has been fixed by wrapping the async generator returned from streaming methods with an `AsyncStreamingResponse` class that implements the async context manager protocol.

### Implementation

A new `AsyncStreamingResponse` wrapper class was added to `posthog/ai/openai/openai_async.py`:

```python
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
```

### Changes Made

1. **Added `AsyncStreamingResponse` class**: This wrapper implements both the async context manager protocol (`__aenter__`, `__aexit__`) and the async iterator protocol (`__aiter__`, `__anext__`).

2. **Updated `WrappedCompletions._create_streaming`**: Changed the return statement from `return async_generator()` to `return AsyncStreamingResponse(async_generator())`.

3. **Updated `WrappedResponses._create_streaming`**: Changed the return statement from `return async_generator()` to `return AsyncStreamingResponse(async_generator())`.

### Result

The streaming response now properly supports the async context manager protocol, allowing pydantic-ai and other libraries to use it with `async with` statements. The wrapper transparently delegates iteration to the underlying async generator while providing the required context manager interface.
