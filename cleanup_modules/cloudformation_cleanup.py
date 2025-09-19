"""
CloudFormation Resource Cleanup Module

Handles cleanup of:
- CloudFormation Stacks
- CloudFormation Stack Sets
- CloudFormation Change Sets
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class CloudFormationCleanup(BaseCleanup):
    """CloudFormation resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "CloudFormation"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get CloudFormation resources to clean up"""
        cf = self.get_client('cloudformation', region)
        resources = []
        
        try:
            # Get CloudFormation stacks
            if not resource_ids or any(not rid.startswith(('stack-set-', 'change-set-')) for rid in resource_ids):
                stacks = self._get_stacks(cf, resource_ids)
                resources.extend(stacks)
            
            # Get CloudFormation stack sets
            if not resource_ids or any(rid.startswith('stack-set-') for rid in resource_ids):
                stack_sets = self._get_stack_sets(cf, resource_ids)
                resources.extend(stack_sets)
            
            # Get CloudFormation change sets
            if not resource_ids or any(rid.startswith('change-set-') for rid in resource_ids):
                change_sets = self._get_change_sets(cf, resource_ids)
                resources.extend(change_sets)
            
        except Exception as e:
            logger.error(f"Failed to get CloudFormation resources: {e}")
        
        return resources
    
    def _get_stacks(self, cf, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get CloudFormation stacks"""
        try:
            if resource_ids:
                stack_names = [rid for rid in resource_ids if not rid.startswith(('stack-set-', 'change-set-'))]
                if stack_names:
                    response = cf.describe_stacks(StackName=stack_names[0])
                    stacks = response['Stacks']
                else:
                    return []
            else:
                response = cf.list_stacks()
                stacks = response.get('StackSummaries', [])
            
            result = []
            for stack in stacks:
                # Skip stacks that are already deleted
                if stack.get('StackStatus') in ['DELETE_COMPLETE']:
                    continue
                
                result.append({
                    'Type': 'stack',
                    'StackName': stack['StackName'],
                    'StackId': stack.get('StackId', ''),
                    'StackStatus': stack['StackStatus'],
                    'CreationTime': stack.get('CreationTime'),
                    'LastUpdatedTime': stack.get('LastUpdatedTime'),
                    'Description': stack.get('Description', ''),
                    'Tags': stack.get('Tags', [])
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get CloudFormation stacks: {e}")
            return []
    
    def _get_stack_sets(self, cf, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get CloudFormation stack sets"""
        try:
            if resource_ids:
                stack_set_names = [rid for rid in resource_ids if rid.startswith('stack-set-')]
                if stack_set_names:
                    response = cf.describe_stack_set(StackSetName=stack_set_names[0])
                    stack_sets = [response['StackSet']]
                else:
                    return []
            else:
                response = cf.list_stack_sets()
                stack_sets = response.get('Summaries', [])
            
            result = []
            for stack_set in stack_sets:
                result.append({
                    'Type': 'stack_set',
                    'StackSetName': stack_set['StackSetName'],
                    'StackSetId': stack_set.get('StackSetId', ''),
                    'Status': stack_set['Status'],
                    'Description': stack_set.get('Description', ''),
                    'CreatedTime': stack_set.get('CreatedTime'),
                    'LastModifiedTime': stack_set.get('LastModifiedTime'),
                    'Tags': stack_set.get('Tags', [])
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get CloudFormation stack sets: {e}")
            return []
    
    def _get_change_sets(self, cf, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get CloudFormation change sets"""
        try:
            if resource_ids:
                change_set_names = [rid for rid in resource_ids if rid.startswith('change-set-')]
                if change_set_names:
                    # Change sets need to be listed by stack name
                    # For now, we'll skip specific change set lookup
                    return []
                else:
                    return []
            else:
                # List all stacks and get their change sets
                stacks_response = cf.list_stacks()
                change_sets = []
                
                for stack in stacks_response.get('StackSummaries', []):
                    if stack['StackStatus'] in ['DELETE_COMPLETE']:
                        continue
                    
                    try:
                        response = cf.list_change_sets(StackName=stack['StackName'])
                        for change_set in response.get('Summaries', []):
                            change_sets.append({
                                'Type': 'change_set',
                                'ChangeSetName': change_set['ChangeSetName'],
                                'ChangeSetId': change_set.get('ChangeSetId', ''),
                                'StackName': stack['StackName'],
                                'Status': change_set['Status'],
                                'Description': change_set.get('Description', ''),
                                'CreationTime': change_set.get('CreationTime'),
                                'StatusReason': change_set.get('StatusReason', '')
                            })
                    except ClientError as e:
                        logger.warning(f"Could not list change sets for stack {stack['StackName']}: {e}")
                        continue
                
                return change_sets
            
        except ClientError as e:
            logger.error(f"Failed to get CloudFormation change sets: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'stack':
            return resource['StackName']
        elif resource_type == 'stack_set':
            return resource['StackSetName']
        elif resource_type == 'change_set':
            return resource['ChangeSetName']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            cf = self.get_client('cloudformation', region)
            
            if resource_type == 'stack':
                # Disable termination protection
                try:
                    cf.update_termination_protection(
                        StackName=resource_id,
                        EnableTerminationProtection=False
                    )
                    logger.info(f"Disabled termination protection for stack {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable termination protection for stack {resource_id}: {e}")
            
            elif resource_type == 'stack_set':
                # Update stack set to disable termination protection
                try:
                    cf.update_stack_set(
                        StackSetName=resource_id,
                        Parameters=[
                            {
                                'ParameterKey': 'TerminationProtection',
                                'ParameterValue': 'false'
                            }
                        ]
                    )
                    logger.info(f"Disabled termination protection for stack set {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable termination protection for stack set {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single CloudFormation resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            cf = self.get_client('cloudformation', region)
            
            if resource_type == 'stack':
                # Delete stack
                cf.delete_stack(StackName=resource_id)
                return True
                
            elif resource_type == 'stack_set':
                # Delete stack set
                cf.delete_stack_set(StackSetName=resource_id)
                return True
                
            elif resource_type == 'change_set':
                # Delete change set
                stack_name = resource['StackName']
                cf.delete_change_set(
                    ChangeSetName=resource_id,
                    StackName=stack_name
                )
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
