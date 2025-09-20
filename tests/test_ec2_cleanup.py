#!/usr/bin/env python3
"""
Unit tests for EC2 Cleanup Module
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cleanup_modules.ec2_cleanup import EC2Cleanup

class TestEC2Cleanup(unittest.TestCase):
    """Test cases for EC2Cleanup class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_tool = Mock()
        self.mock_tool.region = 'us-east-1'
        self.mock_tool.dry_run = False
        self.mock_tool.session = Mock()
        self.cleanup = EC2Cleanup(self.mock_tool)
    
    def test_get_resource_type(self):
        """Test resource type identification"""
        result = self.cleanup.get_resource_type()
        self.assertEqual(result, "EC2")
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_get_instances_success(self, mock_get_client):
        """Test successful instance retrieval"""
        mock_ec2 = Mock()
        mock_ec2.describe_instances.return_value = {
            'Reservations': [
                {
                    'Instances': [
                        {
                            'InstanceId': 'i-1234567890abcdef0',
                            'State': {'Name': 'running'},
                            'InstanceType': 't2.micro',
                            'Tags': []
                        }
                    ]
                }
            ]
        }
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup._get_instances(mock_ec2, None)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['InstanceId'], 'i-1234567890abcdef0')
        self.assertEqual(result[0]['Type'], 'instance')
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_get_volumes_success(self, mock_get_client):
        """Test successful volume retrieval"""
        mock_ec2 = Mock()
        mock_ec2.describe_volumes.return_value = {
            'Volumes': [
                {
                    'VolumeId': 'vol-1234567890abcdef0',
                    'State': 'available',
                    'Size': 8,
                    'VolumeType': 'gp2',
                    'Tags': []
                }
            ]
        }
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup._get_volumes(mock_ec2, None)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['VolumeId'], 'vol-1234567890abcdef0')
        self.assertEqual(result[0]['Type'], 'volume')
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_get_snapshots_success(self, mock_get_client):
        """Test successful snapshot retrieval"""
        mock_ec2 = Mock()
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [
                {
                    'SnapshotId': 'snap-1234567890abcdef0',
                    'State': 'completed',
                    'VolumeSize': 8,
                    'Description': 'Test snapshot',
                    'Tags': []
                }
            ]
        }
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup._get_snapshots(mock_ec2, None)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['SnapshotId'], 'snap-1234567890abcdef0')
        self.assertEqual(result[0]['Type'], 'snapshot')
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_get_amis_success(self, mock_get_client):
        """Test successful AMI retrieval"""
        mock_ec2 = Mock()
        mock_ec2.describe_images.return_value = {
            'Images': [
                {
                    'ImageId': 'ami-1234567890abcdef0',
                    'State': 'available',
                    'Name': 'test-ami',
                    'Description': 'Test AMI',
                    'Tags': []
                }
            ]
        }
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup._get_amis(mock_ec2, None)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['ImageId'], 'ami-1234567890abcdef0')
        self.assertEqual(result[0]['Type'], 'ami')
    
    def test_get_resource_id_instance(self):
        """Test resource ID extraction for instance"""
        resource = {
            'Type': 'instance',
            'InstanceId': 'i-1234567890abcdef0'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'i-1234567890abcdef0')
    
    def test_get_resource_id_volume(self):
        """Test resource ID extraction for volume"""
        resource = {
            'Type': 'volume',
            'VolumeId': 'vol-1234567890abcdef0'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'vol-1234567890abcdef0')
    
    def test_get_resource_id_snapshot(self):
        """Test resource ID extraction for snapshot"""
        resource = {
            'Type': 'snapshot',
            'SnapshotId': 'snap-1234567890abcdef0'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'snap-1234567890abcdef0')
    
    def test_get_resource_id_ami(self):
        """Test resource ID extraction for AMI"""
        resource = {
            'Type': 'ami',
            'ImageId': 'ami-1234567890abcdef0'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'ami-1234567890abcdef0')
    
    def test_get_resource_id_security_group(self):
        """Test resource ID extraction for security group"""
        resource = {
            'Type': 'security_group',
            'GroupId': 'sg-1234567890abcdef0'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'sg-1234567890abcdef0')
    
    def test_get_resource_id_key_pair(self):
        """Test resource ID extraction for key pair"""
        resource = {
            'Type': 'key_pair',
            'KeyName': 'my-key-pair'
        }
        result = self.cleanup.get_resource_id(resource)
        self.assertEqual(result, 'my-key-pair')
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_handle_protection_removal_instance(self, mock_get_client):
        """Test protection removal for instance"""
        mock_ec2 = Mock()
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup.handle_protection_removal('instance', 'i-123')
        
        self.assertTrue(result)
        mock_ec2.modify_instance_attribute.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.get_client')
    def test_handle_protection_removal_volume(self, mock_get_client):
        """Test protection removal for volume"""
        mock_ec2 = Mock()
        mock_ec2.describe_volumes.return_value = {
            'Volumes': [
                {
                    'State': 'in-use',
                    'Attachments': [
                        {'InstanceId': 'i-123', 'VolumeId': 'vol-123'}
                    ]
                }
            ]
        }
        mock_get_client.return_value = mock_ec2
        
        result = self.cleanup.handle_protection_removal('volume', 'vol-123')
        
        self.assertTrue(result)
        mock_ec2.detach_volume.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_instance(self, mock_safe_delete):
        """Test instance deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'instance',
            'InstanceId': 'i-1234567890abcdef0',
            'State': 'running'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_volume(self, mock_safe_delete):
        """Test volume deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'volume',
            'VolumeId': 'vol-1234567890abcdef0'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_snapshot(self, mock_safe_delete):
        """Test snapshot deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'snapshot',
            'SnapshotId': 'snap-1234567890abcdef0'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_ami(self, mock_safe_delete):
        """Test AMI deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'ami',
            'ImageId': 'ami-1234567890abcdef0'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_security_group(self, mock_safe_delete):
        """Test security group deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'security_group',
            'GroupId': 'sg-1234567890abcdef0'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()
    
    @patch('cleanup_modules.ec2_cleanup.EC2Cleanup.safe_delete')
    def test_delete_resource_key_pair(self, mock_safe_delete):
        """Test key pair deletion"""
        mock_safe_delete.return_value = True
        
        resource = {
            'Type': 'key_pair',
            'KeyName': 'my-key-pair'
        }
        
        result = self.cleanup.delete_resource(resource, 'us-east-1')
        
        self.assertTrue(result)
        mock_safe_delete.assert_called_once()

if __name__ == '__main__':
    unittest.main()
