#!/usr/bin/env python3
"""
Provider Orchestrator
====================
Chạy tất cả providers với concurrent limit

Usage:
  python run_all_providers.py                 # Chạy tất cả providers
  python run_all_providers.py --workers 5     # Chỉ định số workers (default: 5)
  python run_all_providers.py --provider ECB  # Chạy một provider cụ thể
  python run_all_providers.py --list          # Liệt kê tất cả providers
"""

import os
import sys
import glob
import time
import logging
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
import subprocess

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [ORCHESTRATOR] - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('orchestrator.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def discover_providers():
    """Tìm tất cả provider files trong thư mục providers/"""
    provider_files = glob.glob('providers/*.py')

    # Filter out __init__.py
    providers = []
    for filepath in provider_files:
        filename = os.path.basename(filepath)
        if filename == '__init__.py':
            continue

        # Extract provider code từ filename
        provider_code = filename.replace('.py', '').upper()
        providers.append({
            'code': provider_code,
            'filepath': filepath,
            'filename': filename
        })

    # Sort by code
    providers.sort(key=lambda x: x['code'])

    return providers


def run_provider(provider_info):
    """
    Chạy một provider.
    Return: (provider_code, success, duration, error_message)
    """
    provider_code = provider_info['code']
    filepath = provider_info['filepath']

    logger.info(f"▶ Starting {provider_code}...")

    start_time = time.time()

    try:
        # Run provider script
        result = subprocess.run(
            [sys.executable, filepath],
            capture_output=True,
            text=True,
            timeout=3600  # 1 hour timeout
        )

        duration = time.time() - start_time

        if result.returncode == 0:
            logger.info(f"✓ {provider_code} completed successfully ({duration:.2f}s)")
            return (provider_code, True, duration, None)
        else:
            error_msg = result.stderr[-500:] if result.stderr else "Unknown error"
            logger.error(f"✗ {provider_code} failed: {error_msg}")
            return (provider_code, False, duration, error_msg)

    except subprocess.TimeoutExpired:
        duration = time.time() - start_time
        error_msg = "Timeout after 1 hour"
        logger.error(f"✗ {provider_code} timeout")
        return (provider_code, False, duration, error_msg)

    except Exception as e:
        duration = time.time() - start_time
        error_msg = str(e)
        logger.error(f"✗ {provider_code} error: {error_msg}")
        return (provider_code, False, duration, error_msg)


def run_all_providers(max_workers=5, provider_filter=None):
    """
    Chạy tất cả providers với concurrent limit.

    Args:
        max_workers: Số lượng providers chạy đồng thời tối đa
        provider_filter: Nếu được chỉ định, chỉ chạy provider này
    """
    logger.info("=" * 80)
    logger.info("Provider Orchestrator - Starting")
    logger.info("=" * 80)

    # Discover providers
    all_providers = discover_providers()

    if not all_providers:
        logger.error("✗ No providers found in providers/ directory")
        sys.exit(1)

    # Filter providers nếu cần
    if provider_filter:
        providers = [p for p in all_providers if p['code'] == provider_filter.upper()]
        if not providers:
            logger.error(f"✗ Provider {provider_filter} not found")
            sys.exit(1)
    else:
        providers = all_providers

    logger.info(f"Found {len(providers)} provider(s) to run")
    logger.info(f"Max concurrent workers: {max_workers}")
    logger.info("")

    # Track results
    results = {
        'success': [],
        'failed': [],
        'total_duration': 0
    }

    overall_start_time = time.time()

    # Run providers with ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_provider = {
            executor.submit(run_provider, provider): provider
            for provider in providers
        }

        # Process results as they complete
        for future in as_completed(future_to_provider):
            provider = future_to_provider[future]

            try:
                provider_code, success, duration, error_msg = future.result()

                if success:
                    results['success'].append({
                        'code': provider_code,
                        'duration': duration
                    })
                else:
                    results['failed'].append({
                        'code': provider_code,
                        'duration': duration,
                        'error': error_msg
                    })

            except Exception as e:
                logger.error(f"Exception processing {provider['code']}: {e}")
                results['failed'].append({
                    'code': provider['code'],
                    'duration': 0,
                    'error': str(e)
                })

    # Overall statistics
    overall_duration = time.time() - overall_start_time

    logger.info("")
    logger.info("=" * 80)
    logger.info("Provider Orchestrator - Completed")
    logger.info("=" * 80)
    logger.info(f"Total providers: {len(providers)}")
    logger.info(f"Success: {len(results['success'])}")
    logger.info(f"Failed: {len(results['failed'])}")
    logger.info(f"Total duration: {overall_duration:.2f}s ({overall_duration/60:.2f} minutes)")

    if results['success']:
        logger.info("")
        logger.info("Successful providers:")
        for item in results['success']:
            logger.info(f"  ✓ {item['code']}: {item['duration']:.2f}s")

    if results['failed']:
        logger.info("")
        logger.info("Failed providers:")
        for item in results['failed']:
            logger.info(f"  ✗ {item['code']}: {item['duration']:.2f}s")
            if item['error']:
                logger.info(f"     Error: {item['error'][:200]}")

    logger.info("=" * 80)

    # Return exit code
    return 0 if len(results['failed']) == 0 else 1


def list_providers():
    """Liệt kê tất cả providers"""
    providers = discover_providers()

    print("=" * 80)
    print(f"Available Providers ({len(providers)} total)")
    print("=" * 80)

    for idx, provider in enumerate(providers, 1):
        print(f"{idx:3d}. {provider['code']:20s} ({provider['filename']})")

    print("=" * 80)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Run all macro data providers with concurrent limit'
    )

    parser.add_argument(
        '--workers',
        type=int,
        default=5,
        help='Số lượng providers chạy đồng thời (default: 5)'
    )

    parser.add_argument(
        '--provider',
        type=str,
        help='Chỉ chạy một provider cụ thể (ví dụ: ECB, IMF)'
    )

    parser.add_argument(
        '--list',
        action='store_true',
        help='Liệt kê tất cả providers có sẵn'
    )

    args = parser.parse_args()

    # List providers mode
    if args.list:
        list_providers()
        sys.exit(0)

    # Run providers
    exit_code = run_all_providers(
        max_workers=args.workers,
        provider_filter=args.provider
    )

    sys.exit(exit_code)


if __name__ == '__main__':
    main()
