"""
Base cleanup module providing common functionality for all AWS service cleanup modules.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from filters import ResourceFilter
except ImportError:
    # Fallback if filters module is not available
    class ResourceFilter:
        def __init__(self, config=None):
            self.config = config or {}
        def should_include_resource(self, resource, resource_type):
            return True

logger = logging.getLogger(__name__)

class BaseCleanup(ABC):
    """Base class for AWS resource cleanup modules"""
    
    def __init__(self, tool):
        self.tool = tool
        self.region = tool.region
        self.dry_run = tool.dry_run
        self.session = tool.session
        self.max_workers = getattr(tool, 'max_workers', 5)
        self.resource_filter = getattr(tool, 'resource_filter', ResourceFilter())
    
    def get_client(self, service_name: str, region: str = None):
        """Get boto3 client for the specified service and region"""
        region = region or self.region
        return self.session.client(service_name, region_name=region)
    
    def get_all_regions(self) -> List[str]:
        """Get list of all AWS regions"""
        return self.tool.get_all_regions()
    
    def run_aws_cli(self, command: List[str], region: str = None, capture_output: bool = True) -> Dict[str, Any]:
        """Run AWS CLI command with optional region override"""
        if region:
            command.extend(['--region', region])
        return self.tool.run_aws_cli(command, capture_output)
    
    def confirm_deletion(self, resource_type: str, resource_id: str) -> bool:
        """Ask for confirmation before deletion"""
        return self.tool.confirm_deletion(resource_type, resource_id)
    
    def log_action(self, action: str, resource_type: str, resource_id: str, region: str = None):
        """Log an action being performed"""
        region_str = f" in {region}" if region else ""
        logger.info(f"{action} {resource_type} '{resource_id}'{region_str}")
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        # This is a placeholder - each service should implement its own protection removal logic
        return True
    
    def safe_delete(self, delete_func, resource_type: str, resource_id: str, region: str = None, **kwargs) -> bool:
        """Safely delete a resource with error handling"""
        try:
            if self.dry_run:
                self.log_action("[DRY RUN] Would delete", resource_type, resource_id, region)
                return True
            
            # Remove protections first
            if not self.handle_protection_removal(resource_type, resource_id, region):
                logger.warning(f"Failed to remove protections for {resource_type} {resource_id}")
                return False
            
            # Confirm deletion
            if not self.confirm_deletion(resource_type, resource_id):
                logger.info(f"Skipping deletion of {resource_type} {resource_id}")
                return False
            
            # Perform deletion
            self.log_action("Deleting", resource_type, resource_id, region)
            result = delete_func(**kwargs)
            
            if result:
                logger.info(f"Successfully deleted {resource_type} {resource_id}")
            else:
                logger.warning(f"Deletion of {resource_type} {resource_id} returned no result")
            
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error'].get('Message', str(e))
            
            if error_code in ['ResourceNotFoundException', 'NoSuchEntity', 'InvalidInstanceID.NotFound']:
                logger.info(f"{resource_type} {resource_id} not found (may already be deleted)")
                return True
            elif error_code in ['OperationNotPermitted', 'UnauthorizedOperation']:
                logger.error(f"Cannot delete {resource_type} {resource_id}: {error_message}")
                return False
            elif error_code in ['DependencyViolation', 'InvalidState']:
                logger.warning(f"Cannot delete {resource_type} {resource_id} due to dependencies: {error_message}")
                return False
            else:
                logger.error(f"Failed to delete {resource_type} {resource_id} ({error_code}): {error_message}")
                return False
        except Exception as e:
            logger.error(f"Unexpected error deleting {resource_type} {resource_id}: {e}")
            return False
    
    def cleanup_single_region(self, region: str, resource_ids: List[str] = None) -> Dict[str, Any]:
        """Clean up resources in a single region"""
        results = {
            'region': region,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'errors': []
        }
        
        try:
            resources = self.get_resources(region, resource_ids)
            
            if not resources:
                logger.info(f"No {self.get_resource_type()} resources found in {region}")
                return results
            
            # Apply filters
            filtered_resources = []
            for resource in resources:
                if self.resource_filter.should_include_resource(resource, self.get_resource_type().lower()):
                    filtered_resources.append(resource)
                else:
                    resource_id = self.get_resource_id(resource)
                    logger.debug(f"Filtered out resource: {resource_id}")
            
            logger.info(f"Found {len(resources)} {self.get_resource_type()} resources in {region}, {len(filtered_resources)} after filtering")
            
            if not filtered_resources:
                logger.info(f"No {self.get_resource_type()} resources match the specified filters in {region}")
                return results
            
            # Process resources in parallel if there are many
            if len(filtered_resources) > 10 and self.max_workers > 1:
                results = self._process_resources_parallel(filtered_resources, region, results)
            else:
                results = self._process_resources_sequential(filtered_resources, region, results)
            
        except Exception as e:
            error_msg = f"Error processing region {region}: {e}"
            results['errors'].append(error_msg)
            logger.error(error_msg)
        
        return results
    
    def _process_resources_sequential(self, resources: List[Dict[str, Any]], region: str, results: Dict[str, Any]) -> Dict[str, Any]:
        """Process resources sequentially"""
        for i, resource in enumerate(resources, 1):
            resource_id = self.get_resource_id(resource)
            logger.info(f"Processing {i}/{len(resources)}: {resource_id}")
            try:
                if self.delete_resource(resource, region):
                    results['success'] += 1
                else:
                    results['skipped'] += 1
            except Exception as e:
                results['failed'] += 1
                error_msg = f"Failed to delete {resource_id}: {e}"
                results['errors'].append(error_msg)
                logger.error(error_msg)
        return results
    
    def _process_resources_parallel(self, resources: List[Dict[str, Any]], region: str, results: Dict[str, Any]) -> Dict[str, Any]:
        """Process resources in parallel"""
        logger.info(f"Processing {len(resources)} resources in parallel with {self.max_workers} workers")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_resource = {
                executor.submit(self._delete_single_resource, resource, region): resource
                for resource in resources
            }
            
            # Process completed tasks
            completed = 0
            for future in as_completed(future_to_resource):
                completed += 1
                resource = future_to_resource[future]
                resource_id = self.get_resource_id(resource)
                
                try:
                    success, error_msg = future.result()
                    if success:
                        results['success'] += 1
                    else:
                        results['skipped'] += 1
                        if error_msg:
                            results['errors'].append(error_msg)
                except Exception as e:
                    results['failed'] += 1
                    error_msg = f"Failed to delete {resource_id}: {e}"
                    results['errors'].append(error_msg)
                    logger.error(error_msg)
                
                logger.info(f"Completed {completed}/{len(resources)}: {resource_id}")
        
        return results
    
    def _delete_single_resource(self, resource: Dict[str, Any], region: str) -> tuple[bool, str]:
        """Delete a single resource and return (success, error_message)"""
        try:
            if self.delete_resource(resource, region):
                return True, None
            else:
                return False, "Resource deletion returned False"
        except Exception as e:
            return False, str(e)
    
    def cleanup(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False) -> bool:
        """Main cleanup method"""
        try:
            if mode == 'full' and all_regions:
                regions = self.get_all_regions()
                logger.info(f"Cleaning up {self.get_resource_type()} across {len(regions)} regions")
            elif mode == 'full':
                regions = [self.region or 'us-east-1']
                logger.info(f"Cleaning up {self.get_resource_type()} in region {regions[0]}")
            else:
                regions = [self.region or 'us-east-1']
            
            total_success = 0
            total_failed = 0
            total_skipped = 0
            all_errors = []
            
            for region in regions:
                logger.info(f"Processing region: {region}")
                results = self.cleanup_single_region(region, resource_ids)
                
                total_success += results['success']
                total_failed += results['failed']
                total_skipped += results['skipped']
                all_errors.extend(results['errors'])
            
            # Summary
            logger.info(f"Cleanup Summary:")
            logger.info(f"  Successfully deleted: {total_success}")
            logger.info(f"  Failed: {total_failed}")
            logger.info(f"  Skipped: {total_skipped}")
            
            if all_errors:
                logger.warning(f"Errors encountered: {len(all_errors)}")
                for error in all_errors:
                    logger.warning(f"  - {error}")
            
            return total_success > 0 or total_skipped > 0
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return False
    
    @abstractmethod
    def get_resource_type(self) -> str:
        """Return the resource type name for logging"""
        pass
    
    @abstractmethod
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get list of resources to clean up"""
        pass
    
    @abstractmethod
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        pass
    
    @abstractmethod
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single resource"""
        pass
