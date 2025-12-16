"""Simple pydantic-ai streaming test script."""

import asyncio
import os
from pydantic_ai import Agent
from pydantic_ai.models.openrouter import OpenRouterModel


async def test_streaming():
    """Test streaming logic with pydantic-ai."""
    # Check if API key is set
    if not os.getenv('OPENROUTER_API_KEY'):
        print("Warning: OPENROUTER_API_KEY not set. Please set it to run this test.")
        print("You can set it with: export OPENROUTER_API_KEY='your-key-here'")
        return
    
    # Create an agent with OpenRouter model
    model = OpenRouterModel('openai/gpt-4o-mini')
    agent = Agent(model, system_prompt='You are a helpful assistant.')
    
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


async def test_streaming_detailed():
    """Test streaming with detailed event information."""
    if not os.getenv('OPENROUTER_API_KEY'):
        print("Warning: OPENROUTER_API_KEY not set. Skipping detailed streaming test.")
        return
    
    model = OpenRouterModel('openai/gpt-4o-mini')
    agent = Agent(model, system_prompt='You are a helpful assistant.')
    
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


def main():
    """Main entry point."""
    print("=" * 50)
    print("Pydantic-AI Streaming Test")
    print("=" * 50)
    
    # Run the streaming test
    asyncio.run(test_streaming())
    
    # Run the detailed streaming test
    asyncio.run(test_streaming_detailed())


if __name__ == "__main__":
    main()
