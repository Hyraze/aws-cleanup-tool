"""
S3 Resource Cleanup Module

Handles cleanup of:
- S3 Buckets (with force delete including versioned buckets)
- S3 Objects (all objects in buckets)
- S3 Object Versions (all versions of objects)
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class S3Cleanup(BaseCleanup):
    """S3 resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "S3"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get S3 resources to clean up"""
        s3 = self.get_client('s3', region)
        resources = []
        
        try:
            # Get S3 buckets
            if not resource_ids:
                response = s3.list_buckets()
                buckets = response.get('Buckets', [])
            else:
                buckets = []
                for bucket_name in resource_ids:
                    try:
                        # Check if bucket exists and get its location
                        response = s3.head_bucket(Bucket=bucket_name)
                        buckets.append({'Name': bucket_name, 'CreationDate': None})
                    except ClientError as e:
                        if e.response['Error']['Code'] != 'NoSuchBucket':
                            logger.warning(f"Could not access bucket {bucket_name}: {e}")
            
            for bucket in buckets:
                bucket_name = bucket['Name']
                
                # Get bucket region
                try:
                    response = s3.get_bucket_location(Bucket=bucket_name)
                    bucket_region = response.get('LocationConstraint', 'us-east-1')
                    if bucket_region is None:
                        bucket_region = 'us-east-1'
                except ClientError as e:
                    logger.warning(f"Could not get region for bucket {bucket_name}: {e}")
                    bucket_region = region or 'us-east-1'
                
                # Only process buckets in the current region
                if bucket_region == region:
                    resources.append({
                        'Type': 'bucket',
                        'BucketName': bucket_name,
                        'Region': bucket_region,
                        'CreationDate': bucket.get('CreationDate'),
                        'Location': bucket_region
                    })
            
        except Exception as e:
            logger.error(f"Failed to get S3 resources: {e}")
        
        return resources
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        return resource['BucketName']
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            s3 = self.get_client('s3', region)
            
            if resource_type == 'bucket':
                # Remove bucket versioning
                try:
                    s3.put_bucket_versioning(
                        Bucket=resource_id,
                        VersioningConfiguration={'Status': 'Suspended'}
                    )
                    logger.info(f"Suspended versioning for bucket {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not suspend versioning for bucket {resource_id}: {e}")
                
                # Remove lifecycle policies
                try:
                    s3.delete_bucket_lifecycle(Bucket=resource_id)
                    logger.info(f"Deleted lifecycle policy for bucket {resource_id}")
                except ClientError as e:
                    if e.response['Error']['Code'] != 'NoSuchLifecycleConfiguration':
                        logger.warning(f"Could not delete lifecycle policy for bucket {resource_id}: {e}")
                
                # Remove bucket policy
                try:
                    s3.delete_bucket_policy(Bucket=resource_id)
                    logger.info(f"Deleted bucket policy for bucket {resource_id}")
                except ClientError as e:
                    if e.response['Error']['Code'] != 'NoSuchBucketPolicy':
                        logger.warning(f"Could not delete bucket policy for bucket {resource_id}: {e}")
                
                # Remove public access block
                try:
                    s3.delete_public_access_block(Bucket=resource_id)
                    logger.info(f"Removed public access block for bucket {resource_id}")
                except ClientError as e:
                    if e.response['Error']['Code'] != 'NoSuchPublicAccessBlockConfiguration':
                        logger.warning(f"Could not remove public access block for bucket {resource_id}: {e}")
                
                # Remove notification configuration
                try:
                    s3.put_bucket_notification_configuration(
                        Bucket=resource_id,
                        NotificationConfiguration={}
                    )
                    logger.info(f"Removed notification configuration for bucket {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not remove notification configuration for bucket {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single S3 resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            s3 = self.get_client('s3', region)
            
            if resource_type == 'bucket':
                # First, delete all objects and versions
                self._delete_all_objects(s3, resource_id)
                
                # Then delete the bucket
                s3.delete_bucket(Bucket=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
    
    def _delete_all_objects(self, s3, bucket_name: str):
        """Delete all objects and versions from a bucket"""
        try:
            # Delete all object versions
            paginator = s3.get_paginator('list_object_versions')
            for page in paginator.paginate(Bucket=bucket_name):
                objects_to_delete = []
                
                # Add delete markers
                for delete_marker in page.get('DeleteMarkers', []):
                    objects_to_delete.append({
                        'Key': delete_marker['Key'],
                        'VersionId': delete_marker['VersionId']
                    })
                
                # Add object versions
                for version in page.get('Versions', []):
                    objects_to_delete.append({
                        'Key': version['Key'],
                        'VersionId': version['VersionId']
                    })
                
                # Delete in batches
                if objects_to_delete:
                    for i in range(0, len(objects_to_delete), 1000):
                        batch = objects_to_delete[i:i+1000]
                        s3.delete_objects(
                            Bucket=bucket_name,
                            Delete={
                                'Objects': batch,
                                'Quiet': True
                            }
                        )
                        logger.info(f"Deleted {len(batch)} objects/versions from bucket {bucket_name}")
            
            # Delete all objects (for buckets without versioning)
            paginator = s3.get_paginator('list_objects_v2')
            for page in paginator.paginate(Bucket=bucket_name):
                objects_to_delete = []
                
                for obj in page.get('Contents', []):
                    objects_to_delete.append({
                        'Key': obj['Key']
                    })
                
                # Delete in batches
                if objects_to_delete:
                    for i in range(0, len(objects_to_delete), 1000):
                        batch = objects_to_delete[i:i+1000]
                        s3.delete_objects(
                            Bucket=bucket_name,
                            Delete={
                                'Objects': batch,
                                'Quiet': True
                            }
                        )
                        logger.info(f"Deleted {len(batch)} objects from bucket {bucket_name}")
            
            logger.info(f"Successfully deleted all objects from bucket {bucket_name}")
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchBucket':
                logger.info(f"Bucket {bucket_name} does not exist")
            else:
                logger.error(f"Failed to delete objects from bucket {bucket_name}: {e}")
                raise
        except Exception as e:
            logger.error(f"Unexpected error deleting objects from bucket {bucket_name}: {e}")
            raise
