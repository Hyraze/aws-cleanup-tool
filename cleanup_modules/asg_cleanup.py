"""
Auto Scaling Groups Cleanup Module

Handles cleanup of:
- Auto Scaling Groups
- Launch Configurations (unused)
- Launch Templates (unused)
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class ASGCleanup(BaseCleanup):
    """Auto Scaling Groups cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "Auto Scaling Group"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get Auto Scaling Groups resources to clean up"""
        autoscaling = self.get_client('autoscaling', region)
        ec2 = self.get_client('ec2', region)
        resources = []
        
        try:
            # Get Auto Scaling Groups
            if not resource_ids or any(not rid.startswith(('launch-config-', 'lt-')) for rid in resource_ids):
                asgs = self._get_auto_scaling_groups(autoscaling, resource_ids)
                resources.extend(asgs)
            
            # Get unused launch configurations
            if not resource_ids or any(rid.startswith('launch-config-') for rid in resource_ids):
                launch_configs = self._get_unused_launch_configurations(autoscaling, resource_ids)
                resources.extend(launch_configs)
            
            # Get unused launch templates
            if not resource_ids or any(rid.startswith('lt-') for rid in resource_ids):
                launch_templates = self._get_unused_launch_templates(ec2, resource_ids)
                resources.extend(launch_templates)
            
        except Exception as e:
            logger.error(f"Failed to get Auto Scaling Groups resources: {e}")
        
        return resources
    
    def _get_auto_scaling_groups(self, autoscaling, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get Auto Scaling Groups"""
        try:
            if resource_ids:
                asg_names = [rid for rid in resource_ids if not rid.startswith(('launch-config-', 'lt-'))]
                if asg_names:
                    response = autoscaling.describe_auto_scaling_groups(AutoScalingGroupNames=asg_names)
                else:
                    return []
            else:
                response = autoscaling.describe_auto_scaling_groups()
            
            asgs = []
            for asg in response['AutoScalingGroups']:
                asgs.append({
                    'Type': 'auto_scaling_group',
                    'AutoScalingGroupName': asg['AutoScalingGroupName'],
                    'AutoScalingGroupARN': asg['AutoScalingGroupARN'],
                    'MinSize': asg['MinSize'],
                    'MaxSize': asg['MaxSize'],
                    'DesiredCapacity': asg['DesiredCapacity'],
                    'Instances': len(asg.get('Instances', [])),
                    'LaunchConfigurationName': asg.get('LaunchConfigurationName'),
                    'LaunchTemplate': asg.get('LaunchTemplate'),
                    'Tags': asg.get('Tags', [])
                })
            
            return asgs
            
        except ClientError as e:
            logger.error(f"Failed to get Auto Scaling Groups: {e}")
            return []
    
    def _get_unused_launch_configurations(self, autoscaling, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused launch configurations"""
        try:
            if resource_ids:
                lc_names = [rid for rid in resource_ids if rid.startswith('launch-config-')]
                if lc_names:
                    response = autoscaling.describe_launch_configurations(LaunchConfigurationNames=lc_names)
                else:
                    return []
            else:
                response = autoscaling.describe_launch_configurations()
            
            # Get all ASGs to find which launch configurations are in use
            asgs_response = autoscaling.describe_auto_scaling_groups()
            used_lc_names = set()
            for asg in asgs_response['AutoScalingGroups']:
                if asg.get('LaunchConfigurationName'):
                    used_lc_names.add(asg['LaunchConfigurationName'])
            
            launch_configs = []
            for lc in response['LaunchConfigurations']:
                # Skip if launch configuration is in use
                if lc['LaunchConfigurationName'] in used_lc_names:
                    continue
                
                launch_configs.append({
                    'Type': 'launch_configuration',
                    'LaunchConfigurationName': lc['LaunchConfigurationName'],
                    'LaunchConfigurationARN': lc['LaunchConfigurationARN'],
                    'ImageId': lc['ImageId'],
                    'InstanceType': lc['InstanceType'],
                    'CreatedTime': lc['CreatedTime'],
                    'Tags': lc.get('Tags', [])
                })
            
            return launch_configs
            
        except ClientError as e:
            logger.error(f"Failed to get launch configurations: {e}")
            return []
    
    def _get_unused_launch_templates(self, ec2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused launch templates"""
        try:
            if resource_ids:
                lt_ids = [rid for rid in resource_ids if rid.startswith('lt-')]
                if lt_ids:
                    response = ec2.describe_launch_templates(LaunchTemplateIds=lt_ids)
                else:
                    return []
            else:
                response = ec2.describe_launch_templates()
            
            # Get all ASGs to find which launch templates are in use
            autoscaling = self.get_client('autoscaling', self.region)
            asgs_response = autoscaling.describe_auto_scaling_groups()
            used_lt_ids = set()
            for asg in asgs_response['AutoScalingGroups']:
                if asg.get('LaunchTemplate') and 'LaunchTemplateId' in asg['LaunchTemplate']:
                    used_lt_ids.add(asg['LaunchTemplate']['LaunchTemplateId'])
            
            launch_templates = []
            for lt in response['LaunchTemplates']:
                # Skip if launch template is in use
                if lt['LaunchTemplateId'] in used_lt_ids:
                    continue
                
                launch_templates.append({
                    'Type': 'launch_template',
                    'LaunchTemplateId': lt['LaunchTemplateId'],
                    'LaunchTemplateName': lt['LaunchTemplateName'],
                    'CreatedBy': lt.get('CreatedBy'),
                    'CreateTime': lt['CreateTime'],
                    'Tags': lt.get('Tags', [])
                })
            
            return launch_templates
            
        except ClientError as e:
            logger.error(f"Failed to get launch templates: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'auto_scaling_group':
            return resource['AutoScalingGroupName']
        elif resource_type == 'launch_configuration':
            return resource['LaunchConfigurationName']
        elif resource_type == 'launch_template':
            return resource['LaunchTemplateId']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            autoscaling = self.get_client('autoscaling', region)
            
            if resource_type == 'auto_scaling_group':
                # Disable termination protection
                try:
                    autoscaling.update_auto_scaling_group(
                        AutoScalingGroupName=resource_id,
                        TerminationPolicies=['Default']
                    )
                    logger.info(f"Disabled termination protection for ASG {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable termination protection for ASG {resource_id}: {e}")
                
                # Set desired capacity to 0
                try:
                    autoscaling.update_auto_scaling_group(
                        AutoScalingGroupName=resource_id,
                        MinSize=0,
                        MaxSize=0,
                        DesiredCapacity=0
                    )
                    logger.info(f"Scaled down ASG {resource_id} to 0 instances")
                    
                    # Wait for instances to terminate
                    import time
                    max_wait = 300  # 5 minutes
                    wait_time = 0
                    while wait_time < max_wait:
                        response = autoscaling.describe_auto_scaling_groups(
                            AutoScalingGroupNames=[resource_id]
                        )
                        if response['AutoScalingGroups']:
                            asg = response['AutoScalingGroups'][0]
                            if len(asg.get('Instances', [])) == 0:
                                break
                        time.sleep(10)
                        wait_time += 10
                    
                except ClientError as e:
                    logger.warning(f"Could not scale down ASG {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single Auto Scaling Groups resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            autoscaling = self.get_client('autoscaling', region)
            ec2 = self.get_client('ec2', region)
            
            if resource_type == 'auto_scaling_group':
                # Delete Auto Scaling Group
                autoscaling.delete_auto_scaling_group(
                    AutoScalingGroupName=resource_id,
                    ForceDelete=True  # Force delete even if instances are still terminating
                )
                return True
                
            elif resource_type == 'launch_configuration':
                # Delete launch configuration
                autoscaling.delete_launch_configuration(
                    LaunchConfigurationName=resource_id
                )
                return True
                
            elif resource_type == 'launch_template':
                # Delete launch template
                ec2.delete_launch_template(
                    LaunchTemplateId=resource_id
                )
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
