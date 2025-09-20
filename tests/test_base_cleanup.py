#!/usr/bin/env python3
"""
Unit tests for Base Cleanup Module
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cleanup_modules.base_cleanup import BaseCleanup

class MockCleanup(BaseCleanup):
    """Mock implementation of BaseCleanup for testing"""
    
    def get_resource_type(self) -> str:
        return "MockResource"
    
    def get_resources(self, region: str, resource_ids: list = None) -> list:
        return [
            {'Type': 'mock', 'Id': 'mock-1'},
            {'Type': 'mock', 'Id': 'mock-2'}
        ]
    
    def get_resource_id(self, resource: dict) -> str:
        return resource['Id']
    
    def delete_resource(self, resource: dict, region: str) -> bool:
        return True

class TestBaseCleanup(unittest.TestCase):
    """Test cases for BaseCleanup class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_tool = Mock()
        self.mock_tool.region = 'us-east-1'
        self.mock_tool.dry_run = False
        self.mock_tool.session = Mock()
        self.mock_tool.get_all_regions.return_value = ['us-east-1', 'us-west-2']
        self.mock_tool.run_aws_cli.return_value = {}
        self.mock_tool.confirm_deletion.return_value = True
        
        self.cleanup = MockCleanup(self.mock_tool)
    
    def test_init(self):
        """Test initialization"""
        self.assertEqual(self.cleanup.region, 'us-east-1')
        self.assertFalse(self.cleanup.dry_run)
        self.assertEqual(self.cleanup.session, self.mock_tool.session)
    
    def test_get_client(self):
        """Test client creation"""
        mock_client = Mock()
        self.cleanup.session.client.return_value = mock_client
        
        result = self.cleanup.get_client('ec2', 'us-west-2')
        
        self.assertEqual(result, mock_client)
        self.cleanup.session.client.assert_called_once_with('ec2', region_name='us-west-2')
    
    def test_get_client_default_region(self):
        """Test client creation with default region"""
        mock_client = Mock()
        self.cleanup.session.client.return_value = mock_client
        
        result = self.cleanup.get_client('ec2')
        
        self.assertEqual(result, mock_client)
        self.cleanup.session.client.assert_called_once_with('ec2', region_name='us-east-1')
    
    def test_get_all_regions(self):
        """Test region retrieval"""
        result = self.cleanup.get_all_regions()
        expected = ['us-east-1', 'us-west-2']
        self.assertEqual(result, expected)
    
    def test_run_aws_cli(self):
        """Test AWS CLI command execution"""
        self.cleanup.run_aws_cli(['aws', 'ec2', 'describe-instances'])
        self.mock_tool.run_aws_cli.assert_called_once_with(['aws', 'ec2', 'describe-instances'], True)
    
    def test_run_aws_cli_with_region(self):
        """Test AWS CLI command execution with region"""
        self.cleanup.run_aws_cli(['aws', 'ec2', 'describe-instances'], 'us-west-2')
        self.mock_tool.run_aws_cli.assert_called_once_with(['aws', 'ec2', 'describe-instances'], True)
    
    def test_confirm_deletion(self):
        """Test deletion confirmation"""
        result = self.cleanup.confirm_deletion('instance', 'i-123')
        self.assertTrue(result)
        self.mock_tool.confirm_deletion.assert_called_once_with('instance', 'i-123')
    
    def test_log_action(self):
        """Test action logging"""
        with patch('cleanup_modules.base_cleanup.logger') as mock_logger:
            self.cleanup.log_action('Deleting', 'instance', 'i-123', 'us-west-2')
            mock_logger.info.assert_called_once_with("Deleting instance 'i-123' in us-west-2")
    
    def test_log_action_no_region(self):
        """Test action logging without region"""
        with patch('cleanup_modules.base_cleanup.logger') as mock_logger:
            self.cleanup.log_action('Deleting', 'instance', 'i-123')
            mock_logger.info.assert_called_once_with("Deleting instance 'i-123'")
    
    def test_handle_protection_removal(self):
        """Test protection removal (base implementation)"""
        result = self.cleanup.handle_protection_removal('instance', 'i-123')
        self.assertTrue(result)
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_dry_run(self, mock_logger):
        """Test safe delete in dry run mode"""
        self.cleanup.dry_run = True
        
        def delete_func():
            return True
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertTrue(result)
        mock_logger.info.assert_called_with("[DRY RUN] Would delete instance 'i-123'")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_success(self, mock_logger):
        """Test successful safe delete"""
        def delete_func():
            return True
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertTrue(result)
        mock_logger.info.assert_any_call("Successfully deleted instance i-123")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_failure(self, mock_logger):
        """Test safe delete failure"""
        def delete_func():
            return False
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertTrue(result)  # Still returns True even if delete_func returns False
        mock_logger.warning.assert_called_with("Deletion of instance i-123 returned no result")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_not_found(self, mock_logger):
        """Test safe delete when resource not found"""
        from botocore.exceptions import ClientError
        
        def delete_func():
            error = ClientError(
                {'Error': {'Code': 'ResourceNotFoundException'}},
                'DescribeInstances'
            )
            raise error
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertTrue(result)
        mock_logger.info.assert_called_with("instance i-123 not found (may already be deleted)")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_operation_not_permitted(self, mock_logger):
        """Test safe delete when operation not permitted"""
        from botocore.exceptions import ClientError
        
        def delete_func():
            error = ClientError(
                {'Error': {'Code': 'OperationNotPermitted'}},
                'DeleteInstance'
            )
            raise error
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertFalse(result)
        mock_logger.error.assert_called()
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_other_error(self, mock_logger):
        """Test safe delete with other error"""
        from botocore.exceptions import ClientError
        
        def delete_func():
            error = ClientError(
                {'Error': {'Code': 'SomeOtherError'}},
                'DeleteInstance'
            )
            raise error
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertFalse(result)
        mock_logger.error.assert_called()
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_safe_delete_unexpected_error(self, mock_logger):
        """Test safe delete with unexpected error"""
        def delete_func():
            raise ValueError("Unexpected error")
        
        result = self.cleanup.safe_delete(delete_func, 'instance', 'i-123')
        
        self.assertFalse(result)
        mock_logger.error.assert_called()
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_single_region_success(self, mock_logger):
        """Test successful single region cleanup"""
        result = self.cleanup.cleanup_single_region('us-east-1')
        
        expected = {
            'region': 'us-east-1',
            'success': 2,
            'failed': 0,
            'skipped': 0,
            'errors': []
        }
        self.assertEqual(result, expected)
        mock_logger.info.assert_any_call("Found 2 MockResource resources in us-east-1")
        mock_logger.info.assert_any_call("Processing 1/2: mock-1")
        mock_logger.info.assert_any_call("Processing 2/2: mock-2")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_single_region_no_resources(self, mock_logger):
        """Test single region cleanup with no resources"""
        # Override get_resources to return empty list
        self.cleanup.get_resources = Mock(return_value=[])
        
        result = self.cleanup.cleanup_single_region('us-east-1')
        
        expected = {
            'region': 'us-east-1',
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'errors': []
        }
        self.assertEqual(result, expected)
        mock_logger.info.assert_called_with("No MockResource resources found in us-east-1")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_single_region_with_errors(self, mock_logger):
        """Test single region cleanup with errors"""
        # Override delete_resource to raise an exception
        def failing_delete(resource, region):
            raise Exception("Delete failed")
        
        self.cleanup.delete_resource = failing_delete
        
        result = self.cleanup.cleanup_single_region('us-east-1')
        
        expected = {
            'region': 'us-east-1',
            'success': 0,
            'failed': 2,
            'skipped': 0,
            'errors': [
                'Failed to delete mock-1: Delete failed',
                'Failed to delete mock-2: Delete failed'
            ]
        }
        self.assertEqual(result, expected)
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_full_mode_single_region(self, mock_logger):
        """Test full cleanup mode in single region"""
        result = self.cleanup.cleanup('full', all_regions=False)
        
        self.assertTrue(result)
        mock_logger.info.assert_any_call("Cleaning up MockResource in region us-east-1")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_full_mode_all_regions(self, mock_logger):
        """Test full cleanup mode across all regions"""
        result = self.cleanup.cleanup('full', all_regions=True)
        
        self.assertTrue(result)
        mock_logger.info.assert_any_call("Cleaning up MockResource across 2 regions")
        mock_logger.info.assert_any_call("Processing region: us-east-1")
        mock_logger.info.assert_any_call("Processing region: us-west-2")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_with_resource_ids(self, mock_logger):
        """Test cleanup with specific resource IDs"""
        result = self.cleanup.cleanup('multiple', resource_ids=['mock-1'], all_regions=False)
        
        self.assertTrue(result)
        mock_logger.info.assert_any_call("Cleaning up MockResource in region us-east-1")
    
    @patch('cleanup_modules.base_cleanup.logger')
    def test_cleanup_failure(self, mock_logger):
        """Test cleanup failure"""
        # Override get_resources to raise an exception
        def failing_get_resources(region, resource_ids):
            raise Exception("Failed to get resources")
        
        self.cleanup.get_resources = failing_get_resources
        
        result = self.cleanup.cleanup('full')
        
        self.assertFalse(result)
        mock_logger.error.assert_called_with("Cleanup failed: Failed to get resources")

if __name__ == '__main__':
    unittest.main()
