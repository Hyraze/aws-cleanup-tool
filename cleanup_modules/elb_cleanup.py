"""
Elastic Load Balancer Cleanup Module

Handles cleanup of:
- Application Load Balancers (ALB)
- Network Load Balancers (NLB)
- Classic Load Balancers (CLB)
- Target Groups (unused)
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class ELBCleanup(BaseCleanup):
    """Elastic Load Balancer cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "Load Balancer"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get ELB resources to clean up"""
        elbv2 = self.get_client('elbv2', region)
        elb = self.get_client('elb', region)
        resources = []
        
        try:
            # Get Application Load Balancers
            if not resource_ids or any(not rid.startswith(('target-group-', 'clb-')) for rid in resource_ids):
                albs = self._get_application_load_balancers(elbv2, resource_ids)
                resources.extend(albs)
            
            # Get Network Load Balancers
            if not resource_ids or any(not rid.startswith(('target-group-', 'clb-')) for rid in resource_ids):
                nlbs = self._get_network_load_balancers(elbv2, resource_ids)
                resources.extend(nlbs)
            
            # Get Classic Load Balancers
            if not resource_ids or any(rid.startswith('clb-') for rid in resource_ids):
                clbs = self._get_classic_load_balancers(elb, resource_ids)
                resources.extend(clbs)
            
            # Get unused target groups
            if not resource_ids or any(rid.startswith('target-group-') for rid in resource_ids):
                target_groups = self._get_unused_target_groups(elbv2, resource_ids)
                resources.extend(target_groups)
            
        except Exception as e:
            logger.error(f"Failed to get ELB resources: {e}")
        
        return resources
    
    def _get_application_load_balancers(self, elbv2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get Application Load Balancers"""
        try:
            if resource_ids:
                alb_arns = [rid for rid in resource_ids if not rid.startswith(('target-group-', 'clb-'))]
                if alb_arns:
                    response = elbv2.describe_load_balancers(LoadBalancerArns=alb_arns)
                else:
                    return []
            else:
                response = elbv2.describe_load_balancers()
            
            albs = []
            for alb in response['LoadBalancers']:
                if alb['Type'] == 'application':
                    albs.append({
                        'Type': 'application_load_balancer',
                        'LoadBalancerArn': alb['LoadBalancerArn'],
                        'LoadBalancerName': alb['LoadBalancerName'],
                        'State': alb['State'],
                        'Scheme': alb['Scheme'],
                        'VpcId': alb['VpcId'],
                        'CreatedTime': alb['CreatedTime']
                    })
            
            return albs
            
        except ClientError as e:
            logger.error(f"Failed to get Application Load Balancers: {e}")
            return []
    
    def _get_network_load_balancers(self, elbv2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get Network Load Balancers"""
        try:
            if resource_ids:
                nlb_arns = [rid for rid in resource_ids if not rid.startswith(('target-group-', 'clb-'))]
                if nlb_arns:
                    response = elbv2.describe_load_balancers(LoadBalancerArns=nlb_arns)
                else:
                    return []
            else:
                response = elbv2.describe_load_balancers()
            
            nlbs = []
            for nlb in response['LoadBalancers']:
                if nlb['Type'] == 'network':
                    nlbs.append({
                        'Type': 'network_load_balancer',
                        'LoadBalancerArn': nlb['LoadBalancerArn'],
                        'LoadBalancerName': nlb['LoadBalancerName'],
                        'State': nlb['State'],
                        'Scheme': nlb['Scheme'],
                        'VpcId': nlb['VpcId'],
                        'CreatedTime': nlb['CreatedTime']
                    })
            
            return nlbs
            
        except ClientError as e:
            logger.error(f"Failed to get Network Load Balancers: {e}")
            return []
    
    def _get_classic_load_balancers(self, elb, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get Classic Load Balancers"""
        try:
            if resource_ids:
                clb_names = [rid for rid in resource_ids if rid.startswith('clb-')]
                if clb_names:
                    response = elb.describe_load_balancers(LoadBalancerNames=clb_names)
                else:
                    return []
            else:
                response = elb.describe_load_balancers()
            
            clbs = []
            for clb in response['LoadBalancerDescriptions']:
                clbs.append({
                    'Type': 'classic_load_balancer',
                    'LoadBalancerName': clb['LoadBalancerName'],
                    'DNSName': clb['DNSName'],
                    'Scheme': clb['Scheme'],
                    'VPCId': clb['VPCId'],
                    'CreatedTime': clb['CreatedTime']
                })
            
            return clbs
            
        except ClientError as e:
            logger.error(f"Failed to get Classic Load Balancers: {e}")
            return []
    
    def _get_unused_target_groups(self, elbv2, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused target groups"""
        try:
            if resource_ids:
                tg_arns = [rid for rid in resource_ids if rid.startswith('target-group-')]
                if tg_arns:
                    response = elbv2.describe_target_groups(TargetGroupArns=tg_arns)
                else:
                    return []
            else:
                response = elbv2.describe_target_groups()
            
            # Get all load balancers to find which target groups are in use
            lbs_response = elbv2.describe_load_balancers()
            used_tg_arns = set()
            
            for lb in lbs_response['LoadBalancers']:
                try:
                    tg_response = elbv2.describe_target_groups(LoadBalancerArn=lb['LoadBalancerArn'])
                    for tg in tg_response['TargetGroups']:
                        used_tg_arns.add(tg['TargetGroupArn'])
                except ClientError:
                    continue
            
            target_groups = []
            for tg in response['TargetGroups']:
                # Skip if target group is in use
                if tg['TargetGroupArn'] in used_tg_arns:
                    continue
                
                target_groups.append({
                    'Type': 'target_group',
                    'TargetGroupArn': tg['TargetGroupArn'],
                    'TargetGroupName': tg['TargetGroupName'],
                    'Protocol': tg['Protocol'],
                    'Port': tg['Port'],
                    'VpcId': tg['VpcId'],
                    'CreatedTime': tg['CreatedTime']
                })
            
            return target_groups
            
        except ClientError as e:
            logger.error(f"Failed to get target groups: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type in ['application_load_balancer', 'network_load_balancer']:
            return resource['LoadBalancerName']
        elif resource_type == 'classic_load_balancer':
            return resource['LoadBalancerName']
        elif resource_type == 'target_group':
            return resource['TargetGroupName']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            elbv2 = self.get_client('elbv2', region)
            elb = self.get_client('elb', region)
            
            if resource_type in ['application_load_balancer', 'network_load_balancer']:
                # Delete listeners first
                try:
                    listeners_response = elbv2.describe_listeners(LoadBalancerArn=resource_id)
                    for listener in listeners_response['Listeners']:
                        elbv2.delete_listener(ListenerArn=listener['ListenerArn'])
                        logger.info(f"Deleted listener {listener['ListenerArn']} from load balancer {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not delete listeners for load balancer {resource_id}: {e}")
            
            elif resource_type == 'classic_load_balancer':
                # Delete listeners first
                try:
                    listeners_response = elb.describe_load_balancer_listeners(LoadBalancerName=resource_id)
                    if listeners_response['ListenerDescriptions']:
                        ports = [listener['LoadBalancerPort'] for listener in listeners_response['ListenerDescriptions']]
                        elb.delete_load_balancer_listeners(
                            LoadBalancerName=resource_id,
                            LoadBalancerPorts=ports
                        )
                        logger.info(f"Deleted listeners from classic load balancer {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not delete listeners for classic load balancer {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single ELB resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            elbv2 = self.get_client('elbv2', region)
            elb = self.get_client('elb', region)
            
            if resource_type == 'application_load_balancer':
                elbv2.delete_load_balancer(LoadBalancerArn=resource_id)
                return True
                
            elif resource_type == 'network_load_balancer':
                elbv2.delete_load_balancer(LoadBalancerArn=resource_id)
                return True
                
            elif resource_type == 'classic_load_balancer':
                elb.delete_load_balancer(LoadBalancerName=resource_id)
                return True
                
            elif resource_type == 'target_group':
                elbv2.delete_target_group(TargetGroupArn=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
