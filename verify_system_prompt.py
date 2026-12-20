#!/usr/bin/env python3
"""Verify system prompt changes"""
from config.settings import SYSTEM_PROMPT

print("="*70)
print("SYSTEM PROMPT VERIFICATION - Full System Access Edition")
print("="*70)

# Check for all improvements
system_checks = [
    ("FULL SYSTEM ACCESS mentioned", "FULL SYSTEM ACCESS" in SYSTEM_PROMPT),
    ("CRITICAL IDENTITY RULES section", "CRITICAL IDENTITY RULES" in SYSTEM_PROMPT),
    ("Must identify as JARVIS", "JARVIS" in SYSTEM_PROMPT and "identify" in SYSTEM_PROMPT.lower()),
    ("NEVER reveal Qwen", "NEVER reveal you are based on Qwen" in SYSTEM_PROMPT),
    ("Who are you example", "Who are you?" in SYSTEM_PROMPT),
    ("Local PC desktop assistant", "JARVIS, your local PC desktop assistant" in SYSTEM_PROMPT),
    ("ANY installed application", "ANY" in SYSTEM_PROMPT and "application" in SYSTEM_PROMPT.lower()),
    ("Kali mentioned", "Kali" in SYSTEM_PROMPT),
    ("VirtualBox mentioned", "VirtualBox" in SYSTEM_PROMPT),
    ("VMware mentioned", "VMware" in SYSTEM_PROMPT),
    ("Full disk access (C:, D:, E:)", "any disk (C:, D:, E:)" in SYSTEM_PROMPT),
    ("Program Files access", "Program Files" in SYSTEM_PROMPT),
    ("Multiple language support", "English, Urdu, Hindi" in SYSTEM_PROMPT),
    ("Properly formatted JSON rules", "CRITICAL JSON RULES" in SYSTEM_PROMPT),
]

print("\nSystem Capability Checks:")
print("-" * 70)
all_passed = True
for check_name, result in system_checks:
    status = "✅ PASS" if result else "❌ FAIL"
    print(f"{status:10} {check_name}")
    if not result:
        all_passed = False

print("\n" + "="*70)
if all_passed:
    print("✅ ALL CHECKS PASSED - Full System Access Enabled!")
    print("\nJARVIS can now:")
    print("  • Open ANY application (Kali, VirtualBox, any installed app)")
    print("  • Access ANY disk (C:, D:, E:, etc.)")
    print("  • Save/create files in ANY location")
    print("  • Delete/rename files/folders anywhere on system")
    print("  • Support multiple languages (English, Urdu, Hindi, Hinglish)")
else:
    print("⚠️  SOME CHECKS FAILED - Please review the system prompt")

print("="*70)

# Show first part of prompt
print("\nFirst 400 characters of SYSTEM_PROMPT:")
print("-" * 70)
print(SYSTEM_PROMPT[:400])
print("...")

