"""
RDS Resource Cleanup Module

Handles cleanup of:
- RDS Instances
- RDS Clusters
- RDS Snapshots
- RDS Cluster Snapshots
- RDS Parameter Groups (unused)
- RDS Subnet Groups (unused)
- RDS Option Groups (unused)
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class RDSCleanup(BaseCleanup):
    """RDS resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "RDS"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get RDS resources to clean up"""
        rds = self.get_client('rds', region)
        resources = []
        
        try:
            # Get RDS instances
            if not resource_ids or any(not rid.startswith(('cluster-', 'snapshot-', 'param-group-', 'subnet-group-', 'option-group-')) for rid in resource_ids):
                instances = self._get_instances(rds, resource_ids)
                resources.extend(instances)
            
            # Get RDS clusters
            if not resource_ids or any(rid.startswith('cluster-') for rid in resource_ids):
                clusters = self._get_clusters(rds, resource_ids)
                resources.extend(clusters)
            
            # Get RDS snapshots
            if not resource_ids or any(rid.startswith('snapshot-') for rid in resource_ids):
                snapshots = self._get_snapshots(rds, resource_ids)
                resources.extend(snapshots)
            
            # Get RDS cluster snapshots
            if not resource_ids or any(rid.startswith('snapshot-') for rid in resource_ids):
                cluster_snapshots = self._get_cluster_snapshots(rds, resource_ids)
                resources.extend(cluster_snapshots)
            
            # Get unused parameter groups
            if not resource_ids or any(rid.startswith('param-group-') for rid in resource_ids):
                param_groups = self._get_unused_parameter_groups(rds, resource_ids)
                resources.extend(param_groups)
            
            # Get unused subnet groups
            if not resource_ids or any(rid.startswith('subnet-group-') for rid in resource_ids):
                subnet_groups = self._get_unused_subnet_groups(rds, resource_ids)
                resources.extend(subnet_groups)
            
            # Get unused option groups
            if not resource_ids or any(rid.startswith('option-group-') for rid in resource_ids):
                option_groups = self._get_unused_option_groups(rds, resource_ids)
                resources.extend(option_groups)
            
        except Exception as e:
            logger.error(f"Failed to get RDS resources: {e}")
        
        return resources
    
    def _get_instances(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get RDS instances"""
        try:
            if resource_ids:
                instance_ids = [rid for rid in resource_ids if not rid.startswith(('cluster-', 'snapshot-', 'param-group-', 'subnet-group-', 'option-group-'))]
                if instance_ids:
                    response = rds.describe_db_instances(DBInstanceIdentifiers=instance_ids)
                else:
                    return []
            else:
                response = rds.describe_db_instances()
            
            instances = []
            for instance in response['DBInstances']:
                instances.append({
                    'Type': 'instance',
                    'DBInstanceIdentifier': instance['DBInstanceIdentifier'],
                    'DBInstanceArn': instance['DBInstanceArn'],
                    'DBInstanceStatus': instance['DBInstanceStatus'],
                    'Engine': instance['Engine'],
                    'EngineVersion': instance['EngineVersion'],
                    'DBInstanceClass': instance['DBInstanceClass'],
                    'AllocatedStorage': instance.get('AllocatedStorage', 0),
                    'StorageType': instance.get('StorageType', ''),
                    'DeletionProtection': instance.get('DeletionProtection', False),
                    'BackupRetentionPeriod': instance.get('BackupRetentionPeriod', 0),
                    'MultiAZ': instance.get('MultiAZ', False),
                    'PubliclyAccessible': instance.get('PubliclyAccessible', False),
                    'VpcId': instance.get('VpcId', ''),
                    'SubnetGroupName': instance.get('DBSubnetGroup', {}).get('DBSubnetGroupName', ''),
                    'ParameterGroupName': instance.get('DBParameterGroups', [{}])[0].get('DBParameterGroupName', ''),
                    'OptionGroupName': instance.get('OptionGroupMemberships', [{}])[0].get('OptionGroupName', ''),
                    'Tags': instance.get('TagList', [])
                })
            
            return instances
            
        except ClientError as e:
            logger.error(f"Failed to get RDS instances: {e}")
            return []
    
    def _get_clusters(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get RDS clusters"""
        try:
            if resource_ids:
                cluster_ids = [rid for rid in resource_ids if rid.startswith('cluster-')]
                if cluster_ids:
                    response = rds.describe_db_clusters(DBClusterIdentifiers=cluster_ids)
                else:
                    return []
            else:
                response = rds.describe_db_clusters()
            
            clusters = []
            for cluster in response['DBClusters']:
                clusters.append({
                    'Type': 'cluster',
                    'DBClusterIdentifier': cluster['DBClusterIdentifier'],
                    'DBClusterArn': cluster['DBClusterArn'],
                    'Status': cluster['Status'],
                    'Engine': cluster['Engine'],
                    'EngineVersion': cluster['EngineVersion'],
                    'DatabaseName': cluster.get('DatabaseName', ''),
                    'DeletionProtection': cluster.get('DeletionProtection', False),
                    'BackupRetentionPeriod': cluster.get('BackupRetentionPeriod', 0),
                    'MultiAZ': cluster.get('MultiAZ', False),
                    'VpcId': cluster.get('VpcId', ''),
                    'DBSubnetGroup': cluster.get('DBSubnetGroup', ''),
                    'DBClusterParameterGroup': cluster.get('DBClusterParameterGroup', ''),
                    'Tags': cluster.get('TagList', [])
                })
            
            return clusters
            
        except ClientError as e:
            logger.error(f"Failed to get RDS clusters: {e}")
            return []
    
    def _get_snapshots(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get RDS snapshots (excluding automated snapshots)"""
        try:
            if resource_ids:
                snapshot_ids = [rid for rid in resource_ids if rid.startswith('snapshot-')]
                if snapshot_ids:
                    response = rds.describe_db_snapshots(DBSnapshotIdentifiers=snapshot_ids)
                else:
                    return []
            else:
                response = rds.describe_db_snapshots()
            
            snapshots = []
            for snapshot in response['DBSnapshots']:
                # Skip automated snapshots
                if snapshot.get('SnapshotType') == 'automated':
                    continue
                
                snapshots.append({
                    'Type': 'snapshot',
                    'DBSnapshotIdentifier': snapshot['DBSnapshotIdentifier'],
                    'DBSnapshotArn': snapshot['DBSnapshotArn'],
                    'DBInstanceIdentifier': snapshot['DBInstanceIdentifier'],
                    'SnapshotCreateTime': snapshot['SnapshotCreateTime'],
                    'Status': snapshot['Status'],
                    'SnapshotType': snapshot.get('SnapshotType', 'manual'),
                    'AllocatedStorage': snapshot.get('AllocatedStorage', 0),
                    'StorageType': snapshot.get('StorageType', ''),
                    'Tags': snapshot.get('TagList', [])
                })
            
            return snapshots
            
        except ClientError as e:
            logger.error(f"Failed to get RDS snapshots: {e}")
            return []
    
    def _get_cluster_snapshots(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get RDS cluster snapshots (excluding automated snapshots)"""
        try:
            if resource_ids:
                snapshot_ids = [rid for rid in resource_ids if rid.startswith('snapshot-')]
                if snapshot_ids:
                    response = rds.describe_db_cluster_snapshots(DBClusterSnapshotIdentifiers=snapshot_ids)
                else:
                    return []
            else:
                response = rds.describe_db_cluster_snapshots()
            
            snapshots = []
            for snapshot in response['DBClusterSnapshots']:
                # Skip automated snapshots
                if snapshot.get('SnapshotType') == 'automated':
                    continue
                
                snapshots.append({
                    'Type': 'cluster_snapshot',
                    'DBClusterSnapshotIdentifier': snapshot['DBClusterSnapshotIdentifier'],
                    'DBClusterSnapshotArn': snapshot['DBClusterSnapshotArn'],
                    'DBClusterIdentifier': snapshot['DBClusterIdentifier'],
                    'SnapshotCreateTime': snapshot['SnapshotCreateTime'],
                    'Status': snapshot['Status'],
                    'SnapshotType': snapshot.get('SnapshotType', 'manual'),
                    'AllocatedStorage': snapshot.get('AllocatedStorage', 0),
                    'StorageType': snapshot.get('StorageType', ''),
                    'Tags': snapshot.get('TagList', [])
                })
            
            return snapshots
            
        except ClientError as e:
            logger.error(f"Failed to get RDS cluster snapshots: {e}")
            return []
    
    def _get_unused_parameter_groups(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused parameter groups"""
        try:
            if resource_ids:
                param_group_names = [rid for rid in resource_ids if rid.startswith('param-group-')]
                if param_group_names:
                    response = rds.describe_db_parameter_groups(DBParameterGroupNames=param_group_names)
                else:
                    return []
            else:
                response = rds.describe_db_parameter_groups()
            
            # Get all instances and clusters to find which parameter groups are in use
            instances_response = rds.describe_db_instances()
            clusters_response = rds.describe_db_clusters()
            
            used_param_groups = set()
            
            # Check instances
            for instance in instances_response['DBInstances']:
                for param_group in instance.get('DBParameterGroups', []):
                    used_param_groups.add(param_group['DBParameterGroupName'])
            
            # Check clusters
            for cluster in clusters_response['DBClusters']:
                if cluster.get('DBClusterParameterGroup'):
                    used_param_groups.add(cluster['DBClusterParameterGroup'])
            
            param_groups = []
            for param_group in response['DBParameterGroups']:
                # Skip if parameter group is in use or is default
                if param_group['DBParameterGroupName'] in used_param_groups or param_group['DBParameterGroupName'].startswith('default.'):
                    continue
                
                param_groups.append({
                    'Type': 'parameter_group',
                    'DBParameterGroupName': param_group['DBParameterGroupName'],
                    'DBParameterGroupArn': param_group['DBParameterGroupArn'],
                    'Description': param_group.get('Description', ''),
                    'Family': param_group.get('DBParameterGroupFamily', ''),
                    'Tags': param_group.get('TagList', [])
                })
            
            return param_groups
            
        except ClientError as e:
            logger.error(f"Failed to get parameter groups: {e}")
            return []
    
    def _get_unused_subnet_groups(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused subnet groups"""
        try:
            if resource_ids:
                subnet_group_names = [rid for rid in resource_ids if rid.startswith('subnet-group-')]
                if subnet_group_names:
                    response = rds.describe_db_subnet_groups(DBSubnetGroupNames=subnet_group_names)
                else:
                    return []
            else:
                response = rds.describe_db_subnet_groups()
            
            # Get all instances and clusters to find which subnet groups are in use
            instances_response = rds.describe_db_instances()
            clusters_response = rds.describe_db_clusters()
            
            used_subnet_groups = set()
            
            # Check instances
            for instance in instances_response['DBInstances']:
                if instance.get('DBSubnetGroup', {}).get('DBSubnetGroupName'):
                    used_subnet_groups.add(instance['DBSubnetGroup']['DBSubnetGroupName'])
            
            # Check clusters
            for cluster in clusters_response['DBClusters']:
                if cluster.get('DBSubnetGroup'):
                    used_subnet_groups.add(cluster['DBSubnetGroup'])
            
            subnet_groups = []
            for subnet_group in response['DBSubnetGroups']:
                # Skip if subnet group is in use
                if subnet_group['DBSubnetGroupName'] in used_subnet_groups:
                    continue
                
                subnet_groups.append({
                    'Type': 'subnet_group',
                    'DBSubnetGroupName': subnet_group['DBSubnetGroupName'],
                    'DBSubnetGroupArn': subnet_group['DBSubnetGroupArn'],
                    'Description': subnet_group.get('Description', ''),
                    'VpcId': subnet_group.get('VpcId', ''),
                    'SubnetGroupStatus': subnet_group.get('SubnetGroupStatus', ''),
                    'Tags': subnet_group.get('TagList', [])
                })
            
            return subnet_groups
            
        except ClientError as e:
            logger.error(f"Failed to get subnet groups: {e}")
            return []
    
    def _get_unused_option_groups(self, rds, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get unused option groups"""
        try:
            if resource_ids:
                option_group_names = [rid for rid in resource_ids if rid.startswith('option-group-')]
                if option_group_names:
                    response = rds.describe_option_groups(OptionGroupNames=option_group_names)
                else:
                    return []
            else:
                response = rds.describe_option_groups()
            
            # Get all instances to find which option groups are in use
            instances_response = rds.describe_db_instances()
            
            used_option_groups = set()
            
            # Check instances
            for instance in instances_response['DBInstances']:
                for option_group in instance.get('OptionGroupMemberships', []):
                    used_option_groups.add(option_group['OptionGroupName'])
            
            option_groups = []
            for option_group in response['OptionGroupsList']:
                # Skip if option group is in use or is default
                if option_group['OptionGroupName'] in used_option_groups or option_group['OptionGroupName'].startswith('default:'):
                    continue
                
                option_groups.append({
                    'Type': 'option_group',
                    'OptionGroupName': option_group['OptionGroupName'],
                    'OptionGroupArn': option_group['OptionGroupArn'],
                    'Description': option_group.get('Description', ''),
                    'EngineName': option_group.get('EngineName', ''),
                    'MajorEngineVersion': option_group.get('MajorEngineVersion', ''),
                    'Tags': option_group.get('TagList', [])
                })
            
            return option_groups
            
        except ClientError as e:
            logger.error(f"Failed to get option groups: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'instance':
            return resource['DBInstanceIdentifier']
        elif resource_type == 'cluster':
            return resource['DBClusterIdentifier']
        elif resource_type == 'snapshot':
            return resource['DBSnapshotIdentifier']
        elif resource_type == 'cluster_snapshot':
            return resource['DBClusterSnapshotIdentifier']
        elif resource_type == 'parameter_group':
            return resource['DBParameterGroupName']
        elif resource_type == 'subnet_group':
            return resource['DBSubnetGroupName']
        elif resource_type == 'option_group':
            return resource['OptionGroupName']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            rds = self.get_client('rds', region)
            
            if resource_type == 'instance':
                # Disable deletion protection
                try:
                    rds.modify_db_instance(
                        DBInstanceIdentifier=resource_id,
                        DeletionProtection=False
                    )
                    logger.info(f"Disabled deletion protection for RDS instance {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable deletion protection for instance {resource_id}: {e}")
                
                # Disable automated backups
                try:
                    rds.modify_db_instance(
                        DBInstanceIdentifier=resource_id,
                        BackupRetentionPeriod=0
                    )
                    logger.info(f"Disabled automated backups for RDS instance {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable automated backups for instance {resource_id}: {e}")
            
            elif resource_type == 'cluster':
                # Disable deletion protection
                try:
                    rds.modify_db_cluster(
                        DBClusterIdentifier=resource_id,
                        DeletionProtection=False
                    )
                    logger.info(f"Disabled deletion protection for RDS cluster {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable deletion protection for cluster {resource_id}: {e}")
                
                # Disable automated backups
                try:
                    rds.modify_db_cluster(
                        DBClusterIdentifier=resource_id,
                        BackupRetentionPeriod=0
                    )
                    logger.info(f"Disabled automated backups for RDS cluster {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not disable automated backups for cluster {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single RDS resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            rds = self.get_client('rds', region)
            
            if resource_type == 'instance':
                # Skip final snapshot for cleanup
                rds.delete_db_instance(
                    DBInstanceIdentifier=resource_id,
                    SkipFinalSnapshot=True
                )
                return True
                
            elif resource_type == 'cluster':
                # Skip final snapshot for cleanup
                rds.delete_db_cluster(
                    DBClusterIdentifier=resource_id,
                    SkipFinalSnapshot=True
                )
                return True
                
            elif resource_type == 'snapshot':
                rds.delete_db_snapshot(DBSnapshotIdentifier=resource_id)
                return True
                
            elif resource_type == 'cluster_snapshot':
                rds.delete_db_cluster_snapshot(DBClusterSnapshotIdentifier=resource_id)
                return True
                
            elif resource_type == 'parameter_group':
                rds.delete_db_parameter_group(DBParameterGroupName=resource_id)
                return True
                
            elif resource_type == 'subnet_group':
                rds.delete_db_subnet_group(DBSubnetGroupName=resource_id)
                return True
                
            elif resource_type == 'option_group':
                rds.delete_option_group(OptionGroupName=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
