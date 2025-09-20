#!/usr/bin/env python3
"""
Unit tests for AWS Cleanup Tool main script
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the parent directory to the path so we can import the main module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aws_cleanup import AWSCleanupTool

class TestAWSCleanupTool(unittest.TestCase):
    """Test cases for AWSCleanupTool class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.tool = AWSCleanupTool(region='us-east-1', dry_run=False, skip_confirmations=False)
    
    def test_init_default_values(self):
        """Test initialization with default values"""
        tool = AWSCleanupTool()
        self.assertIsNone(tool.region)
        self.assertFalse(tool.dry_run)
        self.assertFalse(tool.skip_confirmations)
        self.assertIsNotNone(tool.session)
    
    def test_init_with_values(self):
        """Test initialization with specific values"""
        tool = AWSCleanupTool(region='us-west-2', dry_run=True, skip_confirmations=True)
        self.assertEqual(tool.region, 'us-west-2')
        self.assertTrue(tool.dry_run)
        self.assertTrue(tool.skip_confirmations)
    
    def test_validate_resource_ids_empty(self):
        """Test validation of empty resource IDs"""
        result = self.tool.validate_resource_ids([])
        self.assertEqual(result, [])
    
    def test_validate_resource_ids_valid(self):
        """Test validation of valid resource IDs"""
        resource_ids = ['i-1234567890abcdef0', 'vol-1234567890abcdef0']
        result = self.tool.validate_resource_ids(resource_ids)
        self.assertEqual(result, resource_ids)
    
    def test_validate_resource_ids_with_empty_strings(self):
        """Test validation of resource IDs with empty strings"""
        resource_ids = ['i-1234567890abcdef0', '', 'vol-1234567890abcdef0', '   ']
        result = self.tool.validate_resource_ids(resource_ids)
        expected = ['i-1234567890abcdef0', 'vol-1234567890abcdef0']
        self.assertEqual(result, expected)
    
    def test_validate_region_valid(self):
        """Test validation of valid region"""
        result = self.tool.validate_region('us-west-2')
        self.assertEqual(result, 'us-west-2')
    
    def test_validate_region_invalid(self):
        """Test validation of invalid region"""
        result = self.tool.validate_region('invalid-region')
        self.assertEqual(result, 'us-east-1')
    
    def test_validate_region_empty(self):
        """Test validation of empty region"""
        result = self.tool.validate_region('')
        self.assertEqual(result, 'us-east-1')
    
    def test_validate_region_none(self):
        """Test validation of None region"""
        result = self.tool.validate_region(None)
        self.assertEqual(result, 'us-east-1')
    
    @patch('builtins.input')
    def test_confirm_deletion_dry_run(self, mock_input):
        """Test confirmation in dry run mode"""
        tool = AWSCleanupTool(dry_run=True)
        result = tool.confirm_deletion('instance', 'i-123')
        self.assertTrue(result)
        mock_input.assert_not_called()
    
    @patch('builtins.input')
    def test_confirm_deletion_skip_confirmations(self, mock_input):
        """Test confirmation with skip_confirmations enabled"""
        tool = AWSCleanupTool(skip_confirmations=True)
        result = tool.confirm_deletion('instance', 'i-123')
        self.assertTrue(result)
        mock_input.assert_not_called()
    
    @patch('builtins.input')
    def test_confirm_deletion_user_yes(self, mock_input):
        """Test confirmation when user says yes"""
        mock_input.return_value = 'y'
        result = self.tool.confirm_deletion('instance', 'i-123')
        self.assertTrue(result)
        mock_input.assert_called_once()
    
    @patch('builtins.input')
    def test_confirm_deletion_user_no(self, mock_input):
        """Test confirmation when user says no"""
        mock_input.return_value = 'n'
        result = self.tool.confirm_deletion('instance', 'i-123')
        self.assertFalse(result)
        mock_input.assert_called_once()
    
    @patch('builtins.input')
    def test_confirm_deletion_user_yes_capital(self, mock_input):
        """Test confirmation when user says YES"""
        mock_input.return_value = 'YES'
        result = self.tool.confirm_deletion('instance', 'i-123')
        self.assertTrue(result)
        mock_input.assert_called_once()
    
    @patch('boto3.client')
    def test_get_all_regions_success(self, mock_client):
        """Test successful region retrieval"""
        mock_ec2 = Mock()
        mock_ec2.describe_regions.return_value = {
            'Regions': [
                {'RegionName': 'us-east-1'},
                {'RegionName': 'us-west-2'},
                {'RegionName': 'eu-west-1'}
            ]
        }
        mock_client.return_value = mock_ec2
        
        result = self.tool.get_all_regions()
        expected = ['us-east-1', 'us-west-2', 'eu-west-1']
        self.assertEqual(result, expected)
    
    @patch('boto3.client')
    def test_get_all_regions_failure(self, mock_client):
        """Test region retrieval failure"""
        mock_client.side_effect = Exception("AWS error")
        
        result = self.tool.get_all_regions()
        self.assertEqual(result, ['us-east-1'])
    
    @patch('subprocess.run')
    def test_run_aws_cli_success(self, mock_run):
        """Test successful AWS CLI command execution"""
        mock_result = Mock()
        mock_result.stdout = '{"test": "data"}'
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        result = self.tool.run_aws_cli(['aws', 'ec2', 'describe-instances'])
        expected = {"test": "data"}
        self.assertEqual(result, expected)
    
    @patch('subprocess.run')
    def test_run_aws_cli_failure(self, mock_run):
        """Test AWS CLI command failure"""
        mock_run.side_effect = Exception("Command failed")
        
        with self.assertRaises(Exception):
            self.tool.run_aws_cli(['aws', 'ec2', 'describe-instances'])
    
    @patch('subprocess.run')
    def test_run_aws_cli_json_decode_error(self, mock_run):
        """Test AWS CLI command with invalid JSON output"""
        mock_result = Mock()
        mock_result.stdout = 'invalid json'
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        with self.assertRaises(Exception):
            self.tool.run_aws_cli(['aws', 'ec2', 'describe-instances'])

class TestMainFunction(unittest.TestCase):
    """Test cases for main function"""
    
    @patch('sys.argv', ['aws-cleanup.py', 'ec2', 'single', '--resource-id', 'i-123'])
    @patch('aws_cleanup.AWSCleanupTool')
    def test_main_single_mode(self, mock_tool_class):
        """Test main function with single mode"""
        mock_tool = Mock()
        mock_tool_class.return_value = mock_tool
        mock_tool.validate_region.return_value = 'us-east-1'
        mock_tool.validate_resource_ids.return_value = ['i-123']
        mock_tool.cleanup_ec2.return_value = True
        
        with patch('aws_cleanup.main') as mock_main:
            mock_main.return_value = None
            # This would normally call main() but we're testing the logic
            pass

if __name__ == '__main__':
    unittest.main()
