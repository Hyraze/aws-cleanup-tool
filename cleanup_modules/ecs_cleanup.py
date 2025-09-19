"""
ECS Resource Cleanup Module

Handles cleanup of:
- ECS Clusters
- ECS Services
- ECS Tasks
- Task Definitions (unused)
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class ECSCleanup(BaseCleanup):
    """ECS resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "ECS"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get ECS resources to clean up"""
        ecs = self.get_client('ecs', region)
        resources = []
        
        try:
            # Get clusters
            if not resource_ids or any(not rid.startswith(('service-', 'task-', 'task-definition-')) for rid in resource_ids):
                clusters = self._get_clusters(ecs, resource_ids)
                resources.extend(clusters)
            
            # Get services
            if not resource_ids or any(rid.startswith('service-') for rid in resource_ids):
                services = self._get_services(ecs, resource_ids)
                resources.extend(services)
            
            # Get tasks
            if not resource_ids or any(rid.startswith('task-') for rid in resource_ids):
                tasks = self._get_tasks(ecs, resource_ids)
                resources.extend(tasks)
            
            # Get unused task definitions
            if not resource_ids or any(rid.startswith('task-definition-') for rid in resource_ids):
                task_definitions = self._get_unused_task_definitions(ecs, resource_ids)
                resources.extend(task_definitions)
            
        except Exception as e:
            logger.error(f"Failed to get ECS resources: {e}")
        
        return resources
    
    def _get_clusters(self, ecs, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get ECS clusters"""
        try:
            if resource_ids:
                cluster_names = [rid for rid in resource_ids if not rid.startswith(('service-', 'task-', 'task-definition-'))]
                if cluster_names:
                    response = ecs.describe_clusters(clusters=cluster_names)
                else:
                    return []
            else:
                response = ecs.list_clusters()
                if response['clusterArns']:
                    response = ecs.describe_clusters(clusters=response['clusterArns'])
                else:
                    return []
            
            clusters = []
            for cluster in response['clusters']:
                clusters.append({
                    'Type': 'cluster',
                    'ClusterArn': cluster['clusterArn'],
                    'ClusterName': cluster['clusterName'],
                    'Status': cluster['status'],
                    'RunningTasksCount': cluster.get('runningTasksCount', 0),
                    'PendingTasksCount': cluster.get('pendingTasksCount', 0),
                    'ActiveServicesCount': cluster.get('activeServicesCount', 0)
                })
            
            return clusters
            
        except ClientError as e:
            logger.error(f"Failed to get clusters: {e}")
            return []
    
    def _get_services(self, ecs, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get ECS services"""
        try:
            services = []
            
            # Get all clusters first
            clusters_response = ecs.list_clusters()
            if not clusters_response['clusterArns']:
                return services
            
            for cluster_arn in clusters_response['clusterArns']:
                cluster_name = cluster_arn.split('/')[-1]
                
                if resource_ids:
                    service_arns = [rid for rid in resource_ids if rid.startswith('service-')]
                    if service_arns:
                        try:
                            response = ecs.describe_services(
                                cluster=cluster_name,
                                services=service_arns
                            )
                        except ClientError:
                            continue
                    else:
                        continue
                else:
                    response = ecs.list_services(cluster=cluster_name)
                    if response['serviceArns']:
                        response = ecs.describe_services(
                            cluster=cluster_name,
                            services=response['serviceArns']
                        )
                    else:
                        continue
                
                for service in response['services']:
                    services.append({
                        'Type': 'service',
                        'ServiceArn': service['serviceArn'],
                        'ServiceName': service['serviceName'],
                        'ClusterArn': service['clusterArn'],
                        'Status': service['status'],
                        'RunningCount': service.get('runningCount', 0),
                        'PendingCount': service.get('pendingCount', 0),
                        'DesiredCount': service.get('desiredCount', 0)
                    })
            
            return services
            
        except ClientError as e:
            logger.error(f"Failed to get services: {e}")
            return []
    
    def _get_tasks(self, ecs, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get ECS tasks"""
        try:
            tasks = []
            
            # Get all clusters first
            clusters_response = ecs.list_clusters()
            if not clusters_response['clusterArns']:
                return tasks
            
            for cluster_arn in clusters_response['clusterArns']:
                cluster_name = cluster_arn.split('/')[-1]
                
                if resource_ids:
                    task_arns = [rid for rid in resource_ids if rid.startswith('task-')]
                    if task_arns:
                        try:
                            response = ecs.describe_tasks(
                                cluster=cluster_name,
                                tasks=task_arns
                            )
                        except ClientError:
                            continue
                    else:
                        continue
                else:
                    response = ecs.list_tasks(cluster=cluster_name)
                    if response['taskArns']:
                        response = ecs.describe_tasks(
                            cluster=cluster_name,
                            tasks=response['taskArns']
                        )
                    else:
                        continue
                
                for task in response['tasks']:
                    tasks.append({
                        'Type': 'task',
                        'TaskArn': task['taskArn'],
                        'TaskDefinitionArn': task['taskDefinitionArn'],
                        'ClusterArn': task['clusterArn'],
                        'LastStatus': task['lastStatus'],
                        'DesiredStatus': task['desiredStatus'],
                        'CreatedAt': task.get('createdAt'),
                        'StartedAt': task.get('startedAt')
                    })
            
            return tasks
            
        except ClientError as e:
            logger.error(f"Failed to get tasks: {e}")
            return []
    
    def _get_unused_task_definitions(self, ecs, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused task definitions"""
        try:
            task_definitions = []
            
            if resource_ids:
                task_def_arns = [rid for rid in resource_ids if rid.startswith('task-definition-')]
                if not task_def_arns:
                    return task_definitions
            else:
                response = ecs.list_task_definitions(status='ACTIVE')
                task_def_arns = response['taskDefinitionArns']
            
            # Get all active services to find which task definitions are in use
            active_task_definitions = set()
            
            clusters_response = ecs.list_clusters()
            for cluster_arn in clusters_response['clusterArns']:
                cluster_name = cluster_arn.split('/')[-1]
                
                try:
                    services_response = ecs.list_services(cluster=cluster_name)
                    if services_response['serviceArns']:
                        services = ecs.describe_services(
                            cluster=cluster_name,
                            services=services_response['serviceArns']
                        )
                        
                        for service in services['services']:
                            active_task_definitions.add(service['taskDefinition'])
                except ClientError:
                    continue
            
            # Get task definition details
            for task_def_arn in task_def_arns:
                try:
                    response = ecs.describe_task_definition(taskDefinition=task_def_arn)
                    task_def = response['taskDefinition']
                    
                    # Skip if task definition is in use
                    if task_def_arn in active_task_definitions:
                        continue
                    
                    task_definitions.append({
                        'Type': 'task_definition',
                        'TaskDefinitionArn': task_def['taskDefinitionArn'],
                        'Family': task_def['family'],
                        'Revision': task_def['revision'],
                        'Status': task_def['status'],
                        'RegisteredAt': task_def.get('registeredAt')
                    })
                    
                except ClientError as e:
                    logger.warning(f"Could not get task definition {task_def_arn}: {e}")
                    continue
            
            return task_definitions
            
        except ClientError as e:
            logger.error(f"Failed to get task definitions: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'cluster':
            return resource['ClusterName']
        elif resource_type == 'service':
            return resource['ServiceName']
        elif resource_type == 'task':
            return resource['TaskArn'].split('/')[-1]
        elif resource_type == 'task_definition':
            return resource['TaskDefinitionArn']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            ecs = self.get_client('ecs', region)
            
            if resource_type == 'service':
                # Scale down service to 0 desired count
                try:
                    # Get cluster name from service
                    services_response = ecs.list_services()
                    for cluster_arn in services_response.get('clusterArns', []):
                        cluster_name = cluster_arn.split('/')[-1]
                        try:
                            service_response = ecs.describe_services(
                                cluster=cluster_name,
                                services=[resource_id]
                            )
                            if service_response['services']:
                                service = service_response['services'][0]
                                if service['desiredCount'] > 0:
                                    ecs.update_service(
                                        cluster=cluster_name,
                                        service=resource_id,
                                        desiredCount=0
                                    )
                                    logger.info(f"Scaled down service {resource_id} to 0 desired count")
                                break
                        except ClientError:
                            continue
                except ClientError as e:
                    logger.warning(f"Could not scale down service {resource_id}: {e}")
            
            elif resource_type == 'task':
                # Stop task
                try:
                    # Find which cluster the task belongs to
                    clusters_response = ecs.list_clusters()
                    for cluster_arn in clusters_response['clusterArns']:
                        cluster_name = cluster_arn.split('/')[-1]
                        try:
                            task_response = ecs.describe_tasks(
                                cluster=cluster_name,
                                tasks=[resource_id]
                            )
                            if task_response['tasks']:
                                task = task_response['tasks'][0]
                                if task['lastStatus'] not in ['STOPPED', 'STOPPING']:
                                    ecs.stop_task(
                                        cluster=cluster_name,
                                        task=resource_id,
                                        reason='Cleanup tool'
                                    )
                                    logger.info(f"Stopped task {resource_id}")
                                break
                        except ClientError:
                            continue
                except ClientError as e:
                    logger.warning(f"Could not stop task {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single ECS resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            ecs = self.get_client('ecs', region)
            
            if resource_type == 'cluster':
                # First delete all services in the cluster
                try:
                    services_response = ecs.list_services(cluster=resource_id)
                    if services_response['serviceArns']:
                        for service_arn in services_response['serviceArns']:
                            service_name = service_arn.split('/')[-1]
                            ecs.update_service(
                                cluster=resource_id,
                                service=service_name,
                                desiredCount=0
                            )
                            ecs.delete_service(
                                cluster=resource_id,
                                service=service_name
                            )
                            logger.info(f"Deleted service {service_name} from cluster {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not delete services from cluster {resource_id}: {e}")
                
                # Delete the cluster
                ecs.delete_cluster(cluster=resource_id)
                return True
                
            elif resource_type == 'service':
                # Scale down to 0 and delete
                cluster_name = resource['ClusterArn'].split('/')[-1]
                ecs.update_service(
                    cluster=cluster_name,
                    service=resource_id,
                    desiredCount=0
                )
                ecs.delete_service(
                    cluster=cluster_name,
                    service=resource_id
                )
                return True
                
            elif resource_type == 'task':
                # Stop the task
                cluster_name = resource['ClusterArn'].split('/')[-1]
                ecs.stop_task(
                    cluster=cluster_name,
                    task=resource_id,
                    reason='Cleanup tool'
                )
                return True
                
            elif resource_type == 'task_definition':
                # Deregister task definition
                ecs.deregister_task_definition(taskDefinition=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
