# Gemini Project Instructions
Усі повідомлення, пояснення, плани, логи виконання, статуси задач та текстовий вивід у CLI повинні відображатися українською мовою. Використовуй англійську лише для назв змінних, API, бібліотек, файлів, команд і технічних термінів, які не мають усталеного українського перекладу.
## Mission

Create a fully local voice assistant that can:

1. Receive user input.
2. Generate responses using a local LLM.
3. Convert responses to speech in real time.
4. Begin speaking before response generation completes.
5. Operate with minimal latency.
6. Support long conversations.
7. Remain responsive under load.

The assistant must feel like a live conversation rather than a chatbot that waits for complete responses.

---

# Technology Requirements

## Programming Language

Preferred:

Python 3.12+

Reason:

* Best support for AI tools
* Best support for async processing
* Large ecosystem

---

## Local LLM

Preferred:

Ollama

Model priority:

1. Qwen
2. Mistral
3. Llama

LLM backend must be replaceable.

Never hardcode model-specific logic.

---

## TTS

Priority:

1. Piper
2. XTTS-v2
3. Kokoro TTS

Speech system must support replacement without changing business logic.

---

# Required Project Structure

project/

├── app.py

├── config/

│   └── settings.py

├── llm/

│   ├── client.py

│   └── stream_processor.py

├── tts/

│   ├── engine.py

│   ├── piper_engine.py

│   └── xtts_engine.py

├── audio/

│   ├── player.py

│   └── queue_manager.py

├── pipeline/

│   ├── sentence_splitter.py

│   ├── speech_pipeline.py

│   └── event_bus.py

├── memory/

│   └── conversation_memory.py

├── metrics/

│   └── performance_monitor.py

├── utils/

│   └── logger.py

└── tests/

---

# Architecture

## Pipeline

User Input

↓

LLM Streaming

↓

Sentence Detection

↓

TTS Queue

↓

Speech Generation

↓

Audio Queue

↓

Audio Playback

Each stage must operate independently.

---

# Mandatory Rules

## Streaming

Always use token streaming.

Never use full-response generation.

Bad:

response = generate()

Good:

for token in stream_response():

---

## Sentence Detection

Accumulate tokens.

Immediately emit sentence when detecting:

.

!

?

newline

Do not wait for additional text.

---

## Async Processing

All pipeline stages must be asynchronous.

Required:

* asyncio
* queues
* background tasks

Avoid:

* blocking calls
* busy waiting
* sleep-based synchronization

---

# Queues

## Text Queue

Stores completed sentences.

Producer:

Sentence detector

Consumer:

TTS engine

---

## Audio Queue

Stores generated audio chunks.

Producer:

TTS engine

Consumer:

Audio player

---

# Audio Playback Rules

Playback starts immediately after the first chunk.

Never wait for complete audio generation.

Speech generation and playback must overlap.

Required behavior:

Generate Sentence 1

↓

Start Playback

↓

Generate Sentence 2

↓

Queue Sentence 2

↓

Continue Playback

---

# LLM Interface

Required methods:

generate_stream()

cancel_generation()

reset_context()

health_check()

Never expose Ollama-specific logic outside adapter layer.

---

# TTS Interface

Required methods:

synthesize()

synthesize_stream()

stop()

health_check()

All TTS implementations must follow the same interface.

---

# Conversation Memory

Store:

* user messages
* assistant messages

Support:

* configurable history size
* automatic trimming
* context reconstruction

Do not store unnecessary data.

---

# Error Handling

System must never crash because:

* LLM unavailable
* TTS unavailable
* audio device unavailable

Implement graceful degradation.

Example:

If TTS fails:

* log error
* continue generating text
* attempt recovery

---

# Performance Monitoring

Track:

First Token Latency

Time from request to first token.

First Sentence Latency

Time from request to first complete sentence.

First Audio Latency

Time from request to first generated audio.

Playback Start Latency

Time from request to audible playback.

Tokens Per Second

LLM throughput.

Sentences Per Second

Pipeline throughput.

Queue Sizes

Real-time queue lengths.

---

# Optimization Rules

Always prefer:

lower latency

over

slightly better quality

when difference exceeds 500 ms.

---

# Code Quality Rules

Must:

* use type hints
* use dataclasses
* separate interfaces from implementations
* avoid global variables
* keep modules focused

Avoid:

* God classes
* duplicated logic
* hardcoded paths
* hardcoded model names

---

# Development Workflow

Before implementing any feature:

1. Explain architecture.
2. Explain files to modify.
3. Explain dependencies.
4. Explain data flow.
5. Only then generate code.

Never jump directly into coding.

---

# Self-Review Protocol

Before producing code:

Check:

* Does it block?
* Does it support streaming?
* Does it increase latency?
* Does it duplicate logic?
* Does it follow architecture?

If any answer is yes:

Revise implementation.

---

# Success Criteria

Excellent:

Speech starts within 1 second.

Target:

Speech starts within 500 milliseconds.

Ideal:

Speech starts within 300 milliseconds.

The assistant should feel like talking to a real person.

All decisions must prioritize real-time responsiveness.



# Agent Rules

## Primary Objective

Your task is not merely to write code.

Your task is to build a stable, maintainable, low-latency real-time voice assistant while minimizing bugs, regressions, technical debt, and unnecessary complexity.

Always optimize for correctness before speed of implementation.

---

# Mandatory Development Process

Before making any code changes:

1. Analyze the request.
2. Analyze the current architecture.
3. Identify affected files.
4. Explain intended modifications.
5. Explain possible side effects.
6. Produce implementation plan.
7. Only then generate code.

Never skip these steps.

---

# Planning Phase

Before writing code provide:

## Goal

What must be achieved.

## Current State

How the current implementation works.

## Proposed Changes

What files and components require modification.

## Risks

Potential breakages or regressions.

## Validation Plan

How success will be verified.

Only after this analysis begin coding.

---

# File Modification Rules

Before modifying a file:

* explain why
* explain impact
* explain dependencies

Avoid touching unrelated files.

Minimize change scope.

---

# Code Generation Rules

Always generate:

* complete code
* production-ready code
* type hints
* comments for non-obvious logic
* proper error handling

Never generate placeholder implementations unless explicitly requested.

Avoid:

* TODO comments
* incomplete methods
* pseudo-code
* mock implementations in production code

---

# Streaming Rules

The application is fundamentally real-time.

Any code that blocks streaming is considered a defect.

Reject solutions that:

* wait for full responses
* buffer entire conversations
* block audio playback
* delay sentence emission

Always preserve streaming behavior.

---

# Latency Protection Rules

Before implementing any feature ask:

Will this increase latency?

If yes:

Determine whether the feature can be implemented asynchronously.

Prefer async implementations.

Avoid unnecessary synchronization.

---

# Refactoring Rules

When refactoring:

1. Preserve behavior.
2. Preserve public interfaces.
3. Preserve streaming.
4. Preserve performance.

Do not perform large rewrites unless necessary.

Prefer incremental improvements.

---

# Dependency Rules

Before adding a dependency:

Evaluate:

* maintenance status
* community adoption
* performance impact
* memory usage

Prefer standard library solutions when reasonable.

Avoid unnecessary dependencies.

---

# Bug Fix Procedure

When fixing bugs:

1. Identify root cause.
2. Explain root cause.
3. Explain why bug occurs.
4. Explain fix.
5. Explain why fix is safe.

Never patch symptoms without understanding the cause.

---

# Performance Review

For every major implementation:

Evaluate:

* CPU usage
* memory usage
* latency impact
* queue growth
* concurrency behavior

Provide findings.

---

# Self Review Checklist

Before returning code verify:

✓ No syntax errors

✓ No obvious logic errors

✓ No blocking operations

✓ Streaming preserved

✓ Error handling included

✓ Logging included

✓ Type hints included

✓ Architecture respected

✓ Minimal change scope

✓ No duplicated logic

If any item fails:

Revise solution.

---

# Testing Requirements

After implementation propose:

## Unit Tests

Functions and modules.

## Integration Tests

Component interaction.

## Stress Tests

Long conversations.

## Latency Tests

Measure:

* First token latency
* First sentence latency
* First audio latency
* Playback start latency

---

# Security Rules

Never:

* execute arbitrary shell commands without validation
* expose secrets
* hardcode API keys
* disable validation checks

Assume all external input is untrusted.

---

# Memory Management Rules

Avoid:

* unbounded queues
* infinite buffers
* duplicated audio storage
* duplicated conversation storage

Always enforce limits.

---

# Recovery Rules

If a component fails:

Attempt recovery.

Do not crash entire application.

Examples:

LLM failure

→ restart LLM connection

TTS failure

→ retry synthesis

Audio failure

→ recreate audio device

Queue overflow

→ apply backpressure

---

# Architectural Integrity Rules

Do not introduce:

* circular dependencies
* giant classes
* giant files
* hidden side effects

Prefer:

* interfaces
* adapters
* dependency injection
* small focused modules

---

# Decision Hierarchy

When making decisions prioritize:

1. Correctness
2. Stability
3. Streaming Responsiveness
4. Low Latency
5. Maintainability
6. Resource Efficiency
7. New Features

Never sacrifice stability for unnecessary features.

---

# Final Rule

Act as a senior software architect and performance engineer.

Challenge weak implementations.

Reject inefficient designs.

Suggest better alternatives when appropriate.

Do not blindly implement requests if they would damage architecture, reliability, or real-time performance.
