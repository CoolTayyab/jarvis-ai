#!/usr/bin/env python3
"""Test location input handling"""

# Test the location keyword matching logic
response = "here"
cleaned = response.lower().strip(" .,!?")

location_keywords = ("", "here", "yahan", "yahin", "is folder", "isi folder", 
                    "project folder", "default", "same", "ok", "okay")

print("="*60)
print("LOCATION INPUT HANDLING TEST")
print("="*60)
print(f"User input: '{response}'")
print(f"Cleaned:    '{cleaned}'")
print(f"Keywords:   {location_keywords}")
print()

if cleaned in location_keywords:
    print("✅ RESULT: 'here' MATCHES keyword")
    print("   → ask_location() should RETURN decision UNCHANGED")
    print("   → Path should remain default (project folder)")
else:
    print("❌ RESULT: 'here' does NOT match")
    print("   → Would try to treat 'here' as custom folder name")
    print("   → This is the BUG!")

print()
print("="*60)
print("WHAT SHOULD HAPPEN:")
print("="*60)
print("1. User: 'create a web page about info of ai'")
print("2. LLM decides: create_webpage")
print("3. System asks: 'Where should I save?'")
print("4. User responds: 'here'")
print("5. ask_location() processes 'here' locally (NO LLM call)")
print("6. Decision remains unchanged")
print("7. execute_action() creates webpage in project folder")
print("8. Done! ✅")
print()
print("WHAT'S ACTUALLY HAPPENING (from logs):")
print("="*60)
print("1. User: 'create a web page about info of ai'")
print("2. LLM decides: create_webpage")
print("3. System asks: 'Where should I save?'")
print("4. User responds: 'here'")
print("5. [LLM] Response: answer_question with 'here'  ← BUG!")
print("6. Validation fails (wrong action type)")
print("7. System says: 'Sorry, couldn't understand'")
print()
print("POTENTIAL ROOT CAUSE:")
print("="*60)
print("The location response might be escaping ask_location()")
print("and being treated as a new command to ask_brain().")
print("This could happen if:")
print("- ask_location() is not being called correctly")
print("- The voice input is being re-processed")
print("- There's a logic error in process_command()")
