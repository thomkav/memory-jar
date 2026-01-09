#!/usr/bin/env python3
"""
Validation script for Memory Jar infrastructure setup.
This script validates that all necessary files and configurations are in place.
"""

import os
import sys
from pathlib import Path


def validate_file_exists(filepath: str, description: str) -> bool:
    """Check if a file exists."""
    if Path(filepath).exists():
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description} NOT FOUND: {filepath}")
        return False


def validate_directory_exists(dirpath: str, description: str) -> bool:
    """Check if a directory exists."""
    if Path(dirpath).is_dir():
        print(f"✓ {description}: {dirpath}")
        return True
    else:
        print(f"✗ {description} NOT FOUND: {dirpath}")
        return False


def validate_yaml_syntax(filepath: str) -> bool:
    """Validate YAML syntax."""
    try:
        import yaml
        with open(filepath, 'r') as f:
            yaml.safe_load(f)
        print(f"✓ Valid YAML syntax: {filepath}")
        return True
    except Exception as e:
        print(f"✗ Invalid YAML syntax in {filepath}: {e}")
        return False


def main():
    """Run all validations."""
    print("=" * 60)
    print("Memory Jar Infrastructure Validation")
    print("=" * 60)
    print()

    project_root = Path(__file__).parent.parent
    all_valid = True

    # Check Docker files
    print("Docker Configuration:")
    all_valid &= validate_file_exists(
        project_root / "docker-compose.yml",
        "Docker Compose config"
    )
    all_valid &= validate_file_exists(
        project_root / "Dockerfile.backend",
        "Backend Dockerfile"
    )
    all_valid &= validate_file_exists(
        project_root / "nginx.conf",
        "Nginx config"
    )
    print()

    # Check Python dependencies
    print("Python Dependencies:")
    all_valid &= validate_file_exists(
        project_root / "requirements.txt",
        "Requirements file"
    )
    print()

    # Check environment files
    print("Environment Configuration:")
    all_valid &= validate_file_exists(
        project_root / ".env.example",
        "Environment template"
    )
    print()

    # Check directory structure
    print("Directory Structure:")
    all_valid &= validate_directory_exists(
        project_root / "backend",
        "Backend directory"
    )
    all_valid &= validate_directory_exists(
        project_root / "backend/api",
        "API directory"
    )
    all_valid &= validate_directory_exists(
        project_root / "backend/config",
        "Backend config directory"
    )
    all_valid &= validate_directory_exists(
        project_root / "frontend",
        "Frontend directory"
    )
    all_valid &= validate_directory_exists(
        project_root / "config",
        "Config directory"
    )
    all_valid &= validate_directory_exists(
        project_root / "db",
        "Database directory"
    )
    print()

    # Check configuration files
    print("Configuration Files:")
    config_files = [
        ("config/retrieval_parameters.yaml", "Retrieval parameters"),
        ("config/depth_weights.yaml", "Depth weights"),
        ("config/nlp_config.yaml", "NLP configuration"),
        ("config/visualization_config.yaml", "Visualization config"),
    ]

    for filepath, description in config_files:
        full_path = project_root / filepath
        if validate_file_exists(full_path, description):
            all_valid &= validate_yaml_syntax(full_path)
    print()

    # Check backend files
    print("Backend Files:")
    all_valid &= validate_file_exists(
        project_root / "backend/api/main.py",
        "Main API application"
    )
    all_valid &= validate_file_exists(
        project_root / "backend/config/config_loader.py",
        "Configuration loader"
    )
    all_valid &= validate_file_exists(
        project_root / "backend/config/logging_config.py",
        "Logging configuration"
    )
    print()

    # Check frontend files
    print("Frontend Files:")
    all_valid &= validate_file_exists(
        project_root / "frontend/index.html",
        "Frontend HTML"
    )
    all_valid &= validate_file_exists(
        project_root / "frontend/css/style.css",
        "Frontend CSS"
    )
    all_valid &= validate_file_exists(
        project_root / "frontend/js/api-client.js",
        "API client"
    )
    all_valid &= validate_file_exists(
        project_root / "frontend/js/main.js",
        "Main frontend JS"
    )
    print()

    # Check database files
    print("Database Files:")
    all_valid &= validate_file_exists(
        project_root / "db/init.sql",
        "Database initialization"
    )
    print()

    # Summary
    print("=" * 60)
    if all_valid:
        print("✓ ALL VALIDATIONS PASSED")
        print()
        print("Next steps:")
        print("1. Copy .env.example to .env: cp .env.example .env")
        print("2. Start services: docker-compose up -d")
        print("3. Check health: curl http://localhost:8000/health")
        print("4. Access frontend: http://localhost:3000")
        return 0
    else:
        print("✗ SOME VALIDATIONS FAILED")
        print()
        print("Please fix the issues above before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
