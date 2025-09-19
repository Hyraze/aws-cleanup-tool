#!/usr/bin/env python3
"""
Test script for AWS Cleanup Tool
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported"""
    try:
        from cleanup_modules.ec2_cleanup import EC2Cleanup
        from cleanup_modules.ecs_cleanup import ECSCleanup
        from cleanup_modules.asg_cleanup import ASGCleanup
        from cleanup_modules.sagemaker_cleanup import SageMakerCleanup
        from cleanup_modules.elb_cleanup import ELBCleanup
        from cleanup_modules.rds_cleanup import RDSCleanup
        from cleanup_modules.s3_cleanup import S3Cleanup
        from cleanup_modules.cloudformation_cleanup import CloudFormationCleanup
        print("✓ All cleanup modules imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_main_script():
    """Test that the main script can be imported"""
    try:
        import aws_cleanup
        print("✓ Main script imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Main script import error: {e}")
        return False

def test_help():
    """Test that the help command works"""
    try:
        import subprocess
        result = subprocess.run([
            sys.executable, 'aws-cleanup.py', '--help'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and 'AWS Resource Cleanup Tool' in result.stdout:
            print("✓ Help command works correctly")
            return True
        else:
            print(f"✗ Help command failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"✗ Help command error: {e}")
        return False

if __name__ == '__main__':
    print("Testing AWS Cleanup Tool...")
    print("=" * 40)
    
    tests = [
        test_imports,
        test_main_script,
        test_help
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 40)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("✓ All tests passed!")
        sys.exit(0)
    else:
        print("✗ Some tests failed!")
        sys.exit(1)
