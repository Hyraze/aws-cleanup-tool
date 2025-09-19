"""
EC2 Resource Cleanup Module

Handles cleanup of:
- EC2 instances
- EBS volumes
- EBS snapshots
- AMIs
- Security Groups (unused)
- Key Pairs
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class EC2Cleanup(BaseCleanup):
    """EC2 resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "EC2"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get EC2 resources to clean up"""
        ec2 = self.get_client('ec2', region)
        resources = []
        
        try:
            # Get instances
            if not resource_ids or any(rid.startswith('i-') for rid in resource_ids):
                instances = self._get_instances(ec2, resource_ids)
                resources.extend(instances)
            
            # Get volumes
            if not resource_ids or any(rid.startswith('vol-') for rid in resource_ids):
                volumes = self._get_volumes(ec2, resource_ids)
                resources.extend(volumes)
            
            # Get snapshots
            if not resource_ids or any(rid.startswith('snap-') for rid in resource_ids):
                snapshots = self._get_snapshots(ec2, resource_ids)
                resources.extend(snapshots)
            
            # Get AMIs
            if not resource_ids or any(rid.startswith('ami-') for rid in resource_ids):
                amis = self._get_amis(ec2, resource_ids)
                resources.extend(amis)
            
            # Get security groups (unused)
            if not resource_ids or any(rid.startswith('sg-') for rid in resource_ids):
                security_groups = self._get_unused_security_groups(ec2, resource_ids)
                resources.extend(security_groups)
            
            # Get key pairs
            if not resource_ids or any(rid.startswith('key-') for rid in resource_ids):
                key_pairs = self._get_key_pairs(ec2, resource_ids)
                resources.extend(key_pairs)
            
        except Exception as e:
            logger.error(f"Failed to get EC2 resources: {e}")
        
        return resources
    
    def _get_instances(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get EC2 instances"""
        try:
            filters = [{'Name': 'instance-state-name', 'Values': ['running', 'stopped', 'stopping', 'pending']}]
            
            if resource_ids:
                instance_ids = [rid for rid in resource_ids if rid.startswith('i-')]
                if instance_ids:
                    response = ec2.describe_instances(InstanceIds=instance_ids)
                else:
                    return []
            else:
                response = ec2.describe_instances(Filters=filters)
            
            instances = []
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instances.append({
                        'Type': 'instance',
                        'InstanceId': instance['InstanceId'],
                        'State': instance['State']['Name'],
                        'InstanceType': instance.get('InstanceType', 'unknown'),
                        'Tags': instance.get('Tags', [])
                    })
            
            return instances
            
        except ClientError as e:
            logger.error(f"Failed to get instances: {e}")
            return []
    
    def _get_volumes(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get EBS volumes"""
        try:
            filters = [{'Name': 'status', 'Values': ['available']}]
            
            if resource_ids:
                volume_ids = [rid for rid in resource_ids if rid.startswith('vol-')]
                if volume_ids:
                    response = ec2.describe_volumes(VolumeIds=volume_ids)
                else:
                    return []
            else:
                response = ec2.describe_volumes(Filters=filters)
            
            volumes = []
            for volume in response['Volumes']:
                volumes.append({
                    'Type': 'volume',
                    'VolumeId': volume['VolumeId'],
                    'State': volume['State'],
                    'Size': volume['Size'],
                    'VolumeType': volume['VolumeType'],
                    'Tags': volume.get('Tags', [])
                })
            
            return volumes
            
        except ClientError as e:
            logger.error(f"Failed to get volumes: {e}")
            return []
    
    def _get_snapshots(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get EBS snapshots (excluding AWS managed ones)"""
        try:
            filters = [
                {'Name': 'owner-id', 'Values': [self.session.client('sts').get_caller_identity()['Account']]}
            ]
            
            if resource_ids:
                snapshot_ids = [rid for rid in resource_ids if rid.startswith('snap-')]
                if snapshot_ids:
                    response = ec2.describe_snapshots(SnapshotIds=snapshot_ids)
                else:
                    return []
            else:
                response = ec2.describe_snapshots(Filters=filters)
            
            snapshots = []
            for snapshot in response['Snapshots']:
                # Skip AWS managed snapshots
                if not snapshot.get('Description', '').startswith('Created by CreateImage'):
                    snapshots.append({
                        'Type': 'snapshot',
                        'SnapshotId': snapshot['SnapshotId'],
                        'State': snapshot['State'],
                        'VolumeSize': snapshot['VolumeSize'],
                        'Description': snapshot.get('Description', ''),
                        'Tags': snapshot.get('Tags', [])
                    })
            
            return snapshots
            
        except ClientError as e:
            logger.error(f"Failed to get snapshots: {e}")
            return []
    
    def _get_amis(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get AMIs (excluding AWS managed ones)"""
        try:
            filters = [
                {'Name': 'owner-id', 'Values': [self.session.client('sts').get_caller_identity()['Account']]}
            ]
            
            if resource_ids:
                ami_ids = [rid for rid in resource_ids if rid.startswith('ami-')]
                if ami_ids:
                    response = ec2.describe_images(ImageIds=ami_ids)
                else:
                    return []
            else:
                response = ec2.describe_images(Filters=filters)
            
            amis = []
            for image in response['Images']:
                amis.append({
                    'Type': 'ami',
                    'ImageId': image['ImageId'],
                    'State': image['State'],
                    'Name': image.get('Name', ''),
                    'Description': image.get('Description', ''),
                    'Tags': image.get('Tags', [])
                })
            
            return amis
            
        except ClientError as e:
            logger.error(f"Failed to get AMIs: {e}")
            return []
    
    def _get_unused_security_groups(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused security groups"""
        try:
            if resource_ids:
                sg_ids = [rid for rid in resource_ids if rid.startswith('sg-')]
                if sg_ids:
                    response = ec2.describe_security_groups(GroupIds=sg_ids)
                else:
                    return []
            else:
                response = ec2.describe_security_groups()
            
            security_groups = []
            for sg in response['SecurityGroups']:
                # Skip default security group
                if sg['GroupName'] == 'default':
                    continue
                
                security_groups.append({
                    'Type': 'security_group',
                    'GroupId': sg['GroupId'],
                    'GroupName': sg['GroupName'],
                    'Description': sg.get('Description', ''),
                    'Tags': sg.get('Tags', [])
                })
            
            return security_groups
            
        except ClientError as e:
            logger.error(f"Failed to get security groups: {e}")
            return []
    
    def _get_key_pairs(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get key pairs"""
        try:
            if resource_ids:
                key_names = [rid for rid in resource_ids if not rid.startswith(('i-', 'vol-', 'snap-', 'ami-', 'sg-'))]
                if key_names:
                    response = ec2.describe_key_pairs(KeyNames=key_names)
                else:
                    return []
            else:
                response = ec2.describe_key_pairs()
            
            key_pairs = []
            for key in response['KeyPairs']:
                key_pairs.append({
                    'Type': 'key_pair',
                    'KeyName': key['KeyName'],
                    'KeyPairId': key.get('KeyPairId', ''),
                    'Tags': key.get('Tags', [])
                })
            
            return key_pairs
            
        except ClientError as e:
            logger.error(f"Failed to get key pairs: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'instance':
            return resource['InstanceId']
        elif resource_type == 'volume':
            return resource['VolumeId']
        elif resource_type == 'snapshot':
            return resource['SnapshotId']
        elif resource_type == 'ami':
            return resource['ImageId']
        elif resource_type == 'security_group':
            return resource['GroupId']
        elif resource_type == 'key_pair':
            return resource['KeyName']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            ec2 = self.get_client('ec2', region)
            
            if resource_type == 'instance':
                # Disable termination protection
                try:
                    ec2.modify_instance_attribute(
                        InstanceId=resource_id,
                        DisableApiTermination={'Value': False}
                    )
                    logger.info(f"Disabled termination protection for instance {resource_id}")
                except ClientError as e:
                    if e.response['Error']['Code'] != 'InvalidInstanceID.NotFound':
                        logger.warning(f"Could not disable termination protection for {resource_id}: {e}")
            
            elif resource_type == 'volume':
                # Detach volume if attached
                try:
                    response = ec2.describe_volumes(VolumeIds=[resource_id])
                    if response['Volumes']:
                        volume = response['Volumes'][0]
                        if volume['State'] == 'in-use' and volume.get('Attachments'):
                            for attachment in volume['Attachments']:
                                ec2.detach_volume(VolumeId=resource_id, InstanceId=attachment['InstanceId'])
                                logger.info(f"Detached volume {resource_id} from {attachment['InstanceId']}")
                except ClientError as e:
                    if e.response['Error']['Code'] != 'InvalidVolume.NotFound':
                        logger.warning(f"Could not detach volume {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single EC2 resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            ec2 = self.get_client('ec2', region)
            
            if resource_type == 'instance':
                # Stop instance first if running
                if resource['State'] in ['running', 'pending']:
                    self.log_action("Stopping", "instance", resource_id, region)
                    ec2.stop_instances(InstanceIds=[resource_id])
                    
                    # Wait for instance to stop
                    waiter = ec2.get_waiter('instance_stopped')
                    waiter.wait(InstanceIds=[resource_id])
                
                # Terminate instance
                ec2.terminate_instances(InstanceIds=[resource_id])
                return True
                
            elif resource_type == 'volume':
                ec2.delete_volume(VolumeId=resource_id)
                return True
                
            elif resource_type == 'snapshot':
                ec2.delete_snapshot(SnapshotId=resource_id)
                return True
                
            elif resource_type == 'ami':
                # Deregister AMI first
                ec2.deregister_image(ImageId=resource_id)
                
                # Delete associated snapshots
                try:
                    response = ec2.describe_images(ImageIds=[resource_id])
                    if response['Images']:
                        image = response['Images'][0]
                        for block_device in image.get('BlockDeviceMappings', []):
                            if 'Ebs' in block_device and 'SnapshotId' in block_device['Ebs']:
                                snapshot_id = block_device['Ebs']['SnapshotId']
                                try:
                                    ec2.delete_snapshot(SnapshotId=snapshot_id)
                                    logger.info(f"Deleted snapshot {snapshot_id} associated with AMI {resource_id}")
                                except ClientError as e:
                                    logger.warning(f"Could not delete snapshot {snapshot_id}: {e}")
                except ClientError as e:
                    logger.warning(f"Could not get AMI details for {resource_id}: {e}")
                
                return True
                
            elif resource_type == 'security_group':
                ec2.delete_security_group(GroupId=resource_id)
                return True
                
            elif resource_type == 'key_pair':
                ec2.delete_key_pair(KeyName=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
