#!/usr/bin/env python3
"""
Browser Console Error Checker for Memory Jar

Uses Playwright to open the Memory Jar frontend and capture any console errors,
warnings, or network issues.

Usage:
    python scripts/check_browser_errors.py
    python scripts/check_browser_errors.py --timeout 30
    python scripts/check_browser_errors.py --url http://localhost:3000
"""

import asyncio
import argparse
import sys
from datetime import datetime


async def check_console_errors(url: str, timeout: int = 20):
    """
    Open the Memory Jar frontend and capture console errors.

    Args:
        url: URL to check (default: http://localhost:3000)
        timeout: How long to wait for errors in seconds

    Returns:
        Dict with error summary
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("❌ Playwright not installed")
        print("\nInstall with:")
        print("  pip install playwright")
        print("  playwright install chromium")
        sys.exit(1)

    errors = []
    warnings = []
    network_errors = []
    console_messages = []

    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Set up console listener
        def handle_console(msg):
            msg_type = msg.type
            text = msg.text

            console_messages.append({
                'type': msg_type,
                'text': text,
                'timestamp': datetime.now().isoformat()
            })

            if msg_type == 'error':
                errors.append(text)
            elif msg_type == 'warning':
                warnings.append(text)

        # Set up error listeners
        def handle_page_error(error):
            errors.append(f"Page error: {error}")

        def handle_request_failed(request):
            network_errors.append(f"Failed request: {request.url} - {request.failure}")

        page.on('console', handle_console)
        page.on('pageerror', handle_page_error)
        page.on('requestfailed', handle_request_failed)

        print(f"🌐 Opening {url}...")

        # Navigate to the page
        try:
            await page.goto(url, wait_until='networkidle', timeout=10000)
            print(f"✅ Page loaded successfully")
        except Exception as e:
            print(f"❌ Failed to load page: {e}")
            await browser.close()
            return None

        # Wait for specified timeout to collect errors
        print(f"⏱️  Waiting {timeout} seconds to capture console activity...")
        await asyncio.sleep(timeout)

        # Take screenshot for debugging
        screenshot_path = 'data/browser_screenshot.png'
        await page.screenshot(path=screenshot_path)
        print(f"📸 Screenshot saved to {screenshot_path}")

        await browser.close()

    return {
        'errors': errors,
        'warnings': warnings,
        'network_errors': network_errors,
        'console_messages': console_messages,
        'url': url,
        'timestamp': datetime.now().isoformat()
    }


def print_results(results):
    """Print formatted results."""
    if not results:
        print("\n❌ Failed to collect results")
        return

    print("\n" + "="*80)
    print("BROWSER CONSOLE ERROR REPORT")
    print("="*80)
    print(f"URL: {results['url']}")
    print(f"Timestamp: {results['timestamp']}")
    print(f"Total console messages: {len(results['console_messages'])}")
    print("="*80)

    # Errors
    if results['errors']:
        print(f"\n❌ ERRORS FOUND: {len(results['errors'])}")
        print("-" * 80)
        for i, error in enumerate(results['errors'], 1):
            print(f"{i}. {error}")
    else:
        print("\n✅ No errors found")

    # Warnings
    if results['warnings']:
        print(f"\n⚠️  WARNINGS FOUND: {len(results['warnings'])}")
        print("-" * 80)
        for i, warning in enumerate(results['warnings'], 1):
            print(f"{i}. {warning}")
    else:
        print("\n✅ No warnings found")

    # Network errors
    if results['network_errors']:
        print(f"\n🌐 NETWORK ERRORS FOUND: {len(results['network_errors'])}")
        print("-" * 80)
        for i, error in enumerate(results['network_errors'], 1):
            print(f"{i}. {error}")
    else:
        print("\n✅ No network errors found")

    # Console log summary
    print(f"\n📊 CONSOLE MESSAGE TYPES:")
    print("-" * 80)
    msg_types = {}
    for msg in results['console_messages']:
        msg_type = msg['type']
        msg_types[msg_type] = msg_types.get(msg_type, 0) + 1

    for msg_type, count in sorted(msg_types.items()):
        icon = "❌" if msg_type == "error" else "⚠️" if msg_type == "warning" else "ℹ️"
        print(f"  {icon} {msg_type}: {count}")

    # Detailed messages (if verbose)
    if len(results['console_messages']) > 0:
        print(f"\n📝 ALL CONSOLE MESSAGES:")
        print("-" * 80)
        for i, msg in enumerate(results['console_messages'][:50], 1):
            timestamp = msg['timestamp'].split('T')[1].split('.')[0]
            print(f"{i}. [{timestamp}] [{msg['type']}] {msg['text'][:120]}")
            if len(msg['text']) > 120:
                print(f"   ...{msg['text'][-80:]}")

    print("\n" + "="*80)

    # Summary
    total_issues = len(results['errors']) + len(results['warnings']) + len(results['network_errors'])
    if total_issues == 0:
        print("✅ NO ISSUES FOUND - Browser console is clean!")
    else:
        print(f"⚠️  TOTAL ISSUES: {total_issues}")
        print(f"   - Errors: {len(results['errors'])}")
        print(f"   - Warnings: {len(results['warnings'])}")
        print(f"   - Network: {len(results['network_errors'])}")

    print("="*80)


async def main():
    parser = argparse.ArgumentParser(
        description='Check browser console for errors in Memory Jar frontend'
    )
    parser.add_argument(
        '--url',
        default='http://localhost:3000',
        help='URL to check (default: http://localhost:3000)'
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=20,
        help='Seconds to wait for errors (default: 20)'
    )

    args = parser.parse_args()

    print("="*80)
    print("MEMORY JAR - BROWSER CONSOLE ERROR CHECKER")
    print("="*80)

    results = await check_console_errors(args.url, args.timeout)
    print_results(results)

    # Exit with error code if issues found
    if results and (results['errors'] or results['network_errors']):
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    asyncio.run(main())
