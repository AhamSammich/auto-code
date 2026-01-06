#!/usr/bin/env python3
"""
Quick test script to verify progress indicators work across all renderers.
"""

import time
from autonomous_coding.output import get_renderer


def test_renderer(format_name: str):
    """Test progress indicator for a specific renderer."""
    print(f"\n{'=' * 60}")
    print(f"Testing {format_name.upper()} renderer")
    print('=' * 60)

    renderer = get_renderer(format_name)

    # Test 1: Simple progress
    with renderer.progress("Testing simple progress"):
        time.sleep(2)

    # Test 2: Multiple progress indicators
    with renderer.progress("First operation"):
        time.sleep(1)

    with renderer.progress("Second operation"):
        time.sleep(1)

    # Test 3: Nested (should work)
    with renderer.progress("Outer operation"):
        time.sleep(1)
        with renderer.progress("Inner operation"):
            time.sleep(1)

    print(f"\n{format_name.upper()} renderer test complete!\n")


if __name__ == "__main__":
    # Test all three renderers
    for fmt in ["plain", "rich", "json"]:
        test_renderer(fmt)

    print("\n" + "=" * 60)
    print("All renderer tests complete!")
    print("=" * 60)
