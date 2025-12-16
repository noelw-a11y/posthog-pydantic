"""Simple pydantic-ai streaming test script with PostHog LLM tracking."""

import asyncio
import os
from posthog.ai.openai import AsyncOpenAI
from openai import AsyncOpenAI as OriginalAsyncOpenAI
from posthog import Posthog
from pydantic_ai import Agent
from pydantic_ai.models.openrouter import OpenRouterModel
from pydantic_ai.providers.openrouter import OpenRouterProvider


def create_posthog_client():
    """Create and return PostHog client if API key is set."""
    posthog_api_key = os.getenv('POSTHOG_API_KEY')
    if not posthog_api_key:
        return None
    
    return Posthog(
        posthog_api_key,
        host=os.getenv('POSTHOG_HOST', 'https://us.i.posthog.com')
    )


def create_openrouter_model(model_name='openai/gpt-4o-mini'):
    """Create OpenRouter model with PostHog tracking if available."""
    if not os.getenv('OPENROUTER_API_KEY'):
        raise ValueError("OPENROUTER_API_KEY environment variable must be set")
    
    posthog = create_posthog_client()
    
    
    # Initialize AsyncOpenAI client with PostHog tracking for OpenRouter
    if not os.getenv('DISABLE_POSTHOG'):
        openai_client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv('OPENROUTER_API_KEY'),
            posthog_client=posthog
        )
    else:
        openai_client = OriginalAsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv('OPENROUTER_API_KEY')
        )
    
    # Create OpenRouter provider with the PostHog-wrapped client
    provider = OpenRouterProvider(openai_client=openai_client)
    
    # Create model with the custom provider
    return OpenRouterModel(model_name, provider=provider)


async def test_streaming():
    """Test streaming logic with pydantic-ai and PostHog tracking."""
    # Check if API key is set
    if not os.getenv('OPENROUTER_API_KEY'):
        print("Warning: OPENROUTER_API_KEY not set. Please set it to run this test.")
        print("You can set it with: export OPENROUTER_API_KEY='your-key-here'")
        return
    
    posthog = create_posthog_client()
    if posthog:
        print("PostHog tracking enabled")
    else:
        print("PostHog tracking disabled (POSTHOG_API_KEY not set)")
    
    # Create an agent with OpenRouter model (with PostHog tracking if available)
    try:
        model = create_openrouter_model('openai/gpt-4o-mini')
        agent = Agent(model, system_prompt='You are a helpful assistant.')
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    print("Starting streaming test...\n")
    print("Streaming response chunks:\n")
    print("-" * 50)
    
    # Stream the response
    async with agent.run_stream('Write a short 3-sentence story about a robot learning to code.') as result:
        async for message in result.stream_text():
            # Print each chunk as it arrives
            print(message, end='', flush=True)
    
    print("\n" + "-" * 50)
    print("\nStreaming test completed!")
    
    # Flush PostHog events before exiting
    if posthog:
        posthog.shutdown()


async def test_streaming_detailed():
    """Test streaming with detailed event information and PostHog tracking."""
    if not os.getenv('OPENROUTER_API_KEY'):
        print("Warning: OPENROUTER_API_KEY not set. Skipping detailed streaming test.")
        return
    
    posthog = create_posthog_client()
    if posthog:
        print("PostHog tracking enabled")
    else:
        print("PostHog tracking disabled (POSTHOG_API_KEY not set)")
    
    try:
        model = create_openrouter_model('openai/gpt-4o-mini')
        agent = Agent(model, system_prompt='You are a helpful assistant.')
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    print("\n\nTesting streaming with detailed events...\n")
    print("-" * 50)
    
    chunk_count = 0
    async with agent.run_stream('Count from 1 to 5, one number per line.') as result:
        async for message in result.stream_text():
            chunk_count += 1
            # Print each message chunk
            print(f"[Chunk {chunk_count}] {message}", end='', flush=True)
    
    print("\n" + "-" * 50)
    print(f"\nReceived {chunk_count} streaming events")
    print("Detailed streaming test completed!")
    
    # Flush PostHog events before exiting
    if posthog:
        posthog.shutdown()


async def test_non_streaming():
    """Test non-streaming call with PostHog tracking."""
    if not os.getenv('OPENROUTER_API_KEY'):
        print("Warning: OPENROUTER_API_KEY not set. Skipping non-streaming test.")
        return
    
    posthog = create_posthog_client()
    if posthog:
        print("PostHog tracking enabled")
    else:
        print("PostHog tracking disabled (POSTHOG_API_KEY not set)")
    
    try:
        model = create_openrouter_model('openai/gpt-4o-mini')
        agent = Agent(model, system_prompt='You are a helpful assistant.')
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    print("\n\nTesting non-streaming call...\n")
    print("-" * 50)
    
    # Make a non-streaming call
    result = await agent.run('Tell me a fun fact about hedgehogs')
    print(result.output)
    print("-" * 50)
    print("Non-streaming test completed!")
    
    # Flush PostHog events before exiting
    if posthog:
        posthog.shutdown()


def main():
    """Main entry point."""
    print("=" * 50)
    print("Pydantic-AI Streaming Test with PostHog Tracking")
    print("=" * 50)
    print("\nNote: Set POSTHOG_API_KEY and OPENROUTER_API_KEY environment variables")
    print("      Set POSTHOG_HOST if using a different PostHog instance (default: https://us.i.posthog.com)\n")
    
    # Run the non-streaming test first (simpler)
    asyncio.run(test_non_streaming())
    
    # Run the streaming test
    asyncio.run(test_streaming())
    
    # Run the detailed streaming test
    asyncio.run(test_streaming_detailed())


if __name__ == "__main__":
    main()
