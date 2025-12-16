# PostHog Error Reproduction

This project demonstrates a bug when using PostHog LLM tracking with pydantic-ai streaming functionality.

## Error Description

When running with PostHog enabled, the following error occurs during streaming:

```
TypeError: 'async_generator' object does not support the asynchronous context manager protocol
```

The error occurs at:
- File: `pydantic_ai/models/openai.py`, line 496, in `request_stream`
- When attempting: `async with response:`

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) package manager (or pip)
- OpenRouter API key
- PostHog API key (optional, for reproducing the error)

## Setup

1. Install dependencies:
   ```bash
   uv sync
   # or
   pip install -e .
   ```

## Running Without PostHog

To run the project **without** PostHog tracking (this works correctly):

```bash
export DISABLE_POSTHOG=1
export OPENROUTER_API_KEY='your-openrouter-api-key'
python main.py
```

Or simply don't set `POSTHOG_API_KEY`:

```bash
export OPENROUTER_API_KEY='your-openrouter-api-key'
# Don't set POSTHOG_API_KEY
python main.py
```

## Running With PostHog (Reproduces Error)

To reproduce the error with PostHog tracking enabled:

```bash
export POSTHOG_API_KEY='your-posthog-api-key'
export OPENROUTER_API_KEY='your-openrouter-api-key'
export POSTHOG_HOST='https://us.i.posthog.com'  # Optional, defaults to us.i.posthog.com
python main.py
```

The error will occur during the streaming test. The non-streaming test may complete successfully, but the streaming test will fail with the `TypeError` shown above.

## Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `OPENROUTER_API_KEY` | Yes | Your OpenRouter API key | - |
| `POSTHOG_API_KEY` | No | Your PostHog API key (enables tracking) | - |
| `POSTHOG_HOST` | No | PostHog instance URL | `https://us.i.posthog.com` |
| `DISABLE_POSTHOG` | No | Set to `1` to disable PostHog even if API key is set | - |

## What the Script Does

The script runs three tests:

1. **Non-streaming test**: Makes a regular API call (may work with PostHog)
2. **Streaming test**: Tests streaming functionality (fails with PostHog)
3. **Detailed streaming test**: Tests streaming with chunk counting (fails with PostHog)

## Error Reproduction Steps

For PostHog team to investigate:

1. Clone this repository
2. Install dependencies: `uv sync` or `pip install -e .`
3. Set environment variables:
   ```bash
   export POSTHOG_API_KEY='your-posthog-api-key'
   export OPENROUTER_API_KEY='your-openrouter-api-key'
   ```
4. Run the script: `python main.py`
5. Observe the error during the streaming test

The error traceback shows:
- The error originates from `posthog.ai.openai.AsyncOpenAI` when used with streaming
- The issue is in `pydantic_ai/models/openai.py` line 496 where it tries to use `async with response:`
- The `response` object is an async generator that doesn't support the async context manager protocol

## Technical Details

- **pydantic-ai version**: >=1.33.0
- **posthog version**: >=7.3.1
- **openai version**: >=2.13.0
- **Python version**: 3.12+

The issue appears to be a compatibility problem between:
- PostHog's `AsyncOpenAI` wrapper
- pydantic-ai's streaming implementation
- The async context manager protocol expected by pydantic-ai
