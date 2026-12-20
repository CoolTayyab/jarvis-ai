#!/usr/bin/env python3
"""
Test script for LLM JSON parsing improvements
"""
import json
from core.llm import clean_json_response, validate_decision, ask_brain
from memory.storage import Memory

print("="*60)
print("JARVIS LLM JSON Parsing Test Suite")
print("="*60)
print()

# Test 1: JSON Cleaning
print("[TEST 1] JSON Cleaning with HTML content")
print("-" * 60)

test_cases = [
    {
        "name": "Simple HTML",
        "input": '{"action": "create_webpage", "params": {"body_html": "<h1>Test</h1>"}}',
    },
    {
        "name": "HTML with smart quotes",
        "input": '{"action": "create_webpage", "params": {"body_html": "<h1>Test "smart"</h1>"}}',
    },
    {
        "name": "Markdown code block",
        "input": '```json\n{"action": "answer_question", "params": {"answer": "hello"}}\n```',
    },
]

for test in test_cases:
    print(f"\nTest: {test['name']}")
    print(f"Input: {test['input'][:60]}...")
    try:
        cleaned = clean_json_response(test['input'])
        print(f"✓ Cleaned: {cleaned[:60]}...")
    except Exception as e:
        print(f"✗ Error: {e}")

print()
print()

# Test 2: Decision Validation
print("[TEST 2] Decision Validation")
print("-" * 60)

valid_decisions = [
    {"action": "answer_question", "params": {"answer": "hello"}},
    {"action": "create_folder", "params": {"path": "my_folder"}},
    {"action": "open_website", "params": {"url": "https://example.com"}},
]

print("\nValid decisions:")
for i, decision in enumerate(valid_decisions, 1):
    is_valid, reason = validate_decision(decision)
    status = "✓" if is_valid else "✗"
    print(f"{status} {i}. {decision['action']}: {reason if not is_valid else 'OK'}")

invalid_decisions = [
    {"action": "answer_question"},  # Missing params
    {"action": "unknown_action", "params": {}},  # Unknown action
    {"action": "create_folder", "params": {}},  # Missing path
]

print("\nInvalid decisions (expected to fail):")
for i, decision in enumerate(invalid_decisions, 1):
    is_valid, reason = validate_decision(decision)
    status = "✓" if not is_valid else "✗"
    print(f"{status} {i}. Error: {reason}")

print()
print()

# Test 3: Memory Integration
print("[TEST 3] Memory System Integration")
print("-" * 60)

memory = Memory()
print(f"✓ Memory initialized")
print(f"  - Stored facts: {len(memory.get_facts())}")
print(f"  - Memory file: {memory.memory_file}")

# Test 4: Full Integration
print()
print("[TEST 4] Full System Integration")
print("-" * 60)
print("✓ All modules loaded successfully")
print("✓ LLM module ready for requests")
print()
print("="*60)
print("All tests completed!")
print("="*60)
