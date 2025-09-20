#!/usr/bin/env python3
"""
Resource filtering system for AWS Cleanup Tool
"""

import re
import fnmatch
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class ResourceFilter:
    """Advanced resource filtering system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.filters = self.config.get('filters', {})
    
    def should_include_resource(self, resource: Dict[str, Any], resource_type: str) -> bool:
        """Determine if a resource should be included based on all filters"""
        try:
            # Check tag filters
            if not self._check_tag_filters(resource):
                return False
            
            # Check name filters
            if not self._check_name_filters(resource):
                return False
            
            # Check age filters
            if not self._check_age_filters(resource):
                return False
            
            # Check state filters
            if not self._check_state_filters(resource, resource_type):
                return False
            
            # Check size filters
            if not self._check_size_filters(resource, resource_type):
                return False
            
            # Check custom filters
            if not self._check_custom_filters(resource, resource_type):
                return False
            
            return True
            
        except Exception as e:
            logger.warning(f"Error filtering resource {resource.get('id', 'unknown')}: {e}")
            return True  # Include by default if filtering fails
    
    def _check_tag_filters(self, resource: Dict[str, Any]) -> bool:
        """Check if resource matches tag filters"""
        tag_filters = self.filters.get('tags', {})
        if not tag_filters:
            return True
        
        resource_tags = self._get_resource_tags(resource)
        if not resource_tags:
            return True
        
        # Check include tags
        include_tags = tag_filters.get('include', [])
        if include_tags:
            if not self._matches_any_tag_pattern(resource_tags, include_tags):
                return False
        
        # Check exclude tags
        exclude_tags = tag_filters.get('exclude', [])
        if exclude_tags:
            if self._matches_any_tag_pattern(resource_tags, exclude_tags):
                return False
        
        return True
    
    def _check_name_filters(self, resource: Dict[str, Any]) -> bool:
        """Check if resource matches name filters"""
        name_filters = self.filters.get('names', {})
        if not name_filters:
            return True
        
        resource_name = self._get_resource_name(resource)
        if not resource_name:
            return True
        
        # Check include patterns
        include_patterns = name_filters.get('include_patterns', [])
        if include_patterns:
            if not self._matches_any_pattern(resource_name, include_patterns):
                return False
        
        # Check exclude patterns
        exclude_patterns = name_filters.get('exclude_patterns', [])
        if exclude_patterns:
            if self._matches_any_pattern(resource_name, exclude_patterns):
                return False
        
        return True
    
    def _check_age_filters(self, resource: Dict[str, Any]) -> bool:
        """Check if resource matches age filters"""
        age_filters = self.filters.get('age', {})
        if not age_filters:
            return True
        
        resource_date = self._get_resource_creation_date(resource)
        if not resource_date:
            return True
        
        # Check minimum age
        min_age_days = age_filters.get('min_age_days')
        if min_age_days:
            if resource_date > datetime.now() - timedelta(days=min_age_days):
                return False
        
        # Check maximum age
        max_age_days = age_filters.get('max_age_days')
        if max_age_days:
            if resource_date < datetime.now() - timedelta(days=max_age_days):
                return False
        
        return True
    
    def _check_state_filters(self, resource: Dict[str, Any], resource_type: str) -> bool:
        """Check if resource matches state filters"""
        state_filters = self.filters.get('states', {})
        if not state_filters:
            return True
        
        resource_state = self._get_resource_state(resource, resource_type)
        if not resource_state:
            return True
        
        # Check include states
        include_states = state_filters.get('include', [])
        if include_states:
            if resource_state.lower() not in [s.lower() for s in include_states]:
                return False
        
        # Check exclude states
        exclude_states = state_filters.get('exclude', [])
        if exclude_states:
            if resource_state.lower() in [s.lower() for s in exclude_states]:
                return False
        
        return True
    
    def _check_size_filters(self, resource: Dict[str, Any], resource_type: str) -> bool:
        """Check if resource matches size filters"""
        size_filters = self.filters.get('sizes', {})
        if not size_filters:
            return True
        
        resource_size = self._get_resource_size(resource, resource_type)
        if resource_size is None:
            return True
        
        # Check minimum size
        min_size = size_filters.get('min_size_gb')
        if min_size:
            if resource_size < min_size:
                return False
        
        # Check maximum size
        max_size = size_filters.get('max_size_gb')
        if max_size:
            if resource_size > max_size:
                return False
        
        return True
    
    def _check_custom_filters(self, resource: Dict[str, Any], resource_type: str) -> bool:
        """Check custom filters"""
        custom_filters = self.filters.get('custom', {})
        if not custom_filters:
            return True
        
        # Check resource type specific filters
        type_filters = custom_filters.get(resource_type, {})
        if not type_filters:
            return True
        
        # Check instance type filters (for EC2)
        if resource_type == 'ec2' and 'instance_types' in type_filters:
            instance_type = resource.get('InstanceType', '')
            allowed_types = type_filters['instance_types']
            if allowed_types and instance_type not in allowed_types:
                return False
        
        # Check engine filters (for RDS)
        if resource_type == 'rds' and 'engines' in type_filters:
            engine = resource.get('Engine', '')
            allowed_engines = type_filters['engines']
            if allowed_engines and engine not in allowed_engines:
                return False
        
        return True
    
    def _get_resource_tags(self, resource: Dict[str, Any]) -> Dict[str, str]:
        """Extract tags from resource"""
        tags = {}
        
        # Try different tag formats
        if 'Tags' in resource:
            for tag in resource['Tags']:
                if isinstance(tag, dict) and 'Key' in tag and 'Value' in tag:
                    tags[tag['Key']] = tag['Value']
        elif 'TagList' in resource:
            for tag in resource['TagList']:
                if isinstance(tag, dict) and 'Key' in tag and 'Value' in tag:
                    tags[tag['Key']] = tag['Value']
        
        return tags
    
    def _get_resource_name(self, resource: Dict[str, Any]) -> str:
        """Extract resource name"""
        name_fields = ['Name', 'ResourceName', 'InstanceName', 'BucketName', 'ClusterName']
        
        for field in name_fields:
            if field in resource and resource[field]:
                return str(resource[field])
        
        # Try to get name from tags
        tags = self._get_resource_tags(resource)
        return tags.get('Name', '')
    
    def _get_resource_creation_date(self, resource: Dict[str, Any]) -> Optional[datetime]:
        """Extract resource creation date"""
        date_fields = ['CreationTime', 'CreatedTime', 'LaunchTime', 'CreationDate']
        
        for field in date_fields:
            if field in resource and resource[field]:
                try:
                    if isinstance(resource[field], str):
                        # Try different date formats
                        for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S']:
                            try:
                                return datetime.strptime(resource[field], fmt)
                            except ValueError:
                                continue
                    elif hasattr(resource[field], 'isoformat'):
                        return resource[field]
                except Exception:
                    continue
        
        return None
    
    def _get_resource_state(self, resource: Dict[str, Any], resource_type: str) -> str:
        """Extract resource state"""
        state_fields = ['State', 'Status', 'InstanceStatus', 'DBInstanceStatus']
        
        for field in state_fields:
            if field in resource and resource[field]:
                if isinstance(resource[field], dict) and 'Name' in resource[field]:
                    return resource[field]['Name']
                elif isinstance(resource[field], str):
                    return resource[field]
        
        return ''
    
    def _get_resource_size(self, resource: Dict[str, Any], resource_type: str) -> Optional[float]:
        """Extract resource size in GB"""
        if resource_type == 'ec2':
            # For volumes
            if 'Size' in resource:
                return float(resource['Size'])
        elif resource_type == 's3':
            # S3 doesn't have size in the bucket listing
            return None
        elif resource_type == 'rds':
            # For RDS instances
            if 'AllocatedStorage' in resource:
                return float(resource['AllocatedStorage'])
        
        return None
    
    def _matches_any_tag_pattern(self, tags: Dict[str, str], patterns: List[str]) -> bool:
        """Check if any tag matches any pattern"""
        for pattern in patterns:
            if '=' in pattern:
                key, value_pattern = pattern.split('=', 1)
                if key in tags and self._matches_pattern(tags[key], value_pattern):
                    return True
            else:
                # Check if any tag key or value matches the pattern
                for tag_key, tag_value in tags.items():
                    if self._matches_pattern(tag_key, pattern) or self._matches_pattern(tag_value, pattern):
                        return True
        return False
    
    def _matches_any_pattern(self, text: str, patterns: List[str]) -> bool:
        """Check if text matches any pattern"""
        for pattern in patterns:
            if self._matches_pattern(text, pattern):
                return True
        return False
    
    def _matches_pattern(self, text: str, pattern: str) -> bool:
        """Check if text matches a pattern (supports wildcards and regex)"""
        if not text or not pattern:
            return False
        
        # Try glob pattern first
        if fnmatch.fnmatch(text.lower(), pattern.lower()):
            return True
        
        # Try regex pattern
        try:
            if pattern.startswith('^') or pattern.endswith('$') or '.*' in pattern:
                if re.search(pattern, text, re.IGNORECASE):
                    return True
        except re.error:
            pass
        
        return False

def create_filter_from_args(args) -> ResourceFilter:
    """Create filter from command line arguments"""
    filters = {}
    
    # Tag filters
    if hasattr(args, 'include_tags') and args.include_tags:
        filters['tags'] = {'include': args.include_tags}
    if hasattr(args, 'exclude_tags') and args.exclude_tags:
        if 'tags' not in filters:
            filters['tags'] = {}
        filters['tags']['exclude'] = args.exclude_tags
    
    # Name filters
    if hasattr(args, 'include_names') and args.include_names:
        filters['names'] = {'include_patterns': args.include_names}
    if hasattr(args, 'exclude_names') and args.exclude_names:
        if 'names' not in filters:
            filters['names'] = {}
        filters['names']['exclude_patterns'] = args.exclude_names
    
    # Age filters
    if hasattr(args, 'min_age_days') and args.min_age_days:
        filters['age'] = {'min_age_days': args.min_age_days}
    if hasattr(args, 'max_age_days') and args.max_age_days:
        if 'age' not in filters:
            filters['age'] = {}
        filters['age']['max_age_days'] = args.max_age_days
    
    # State filters
    if hasattr(args, 'include_states') and args.include_states:
        filters['states'] = {'include': args.include_states}
    if hasattr(args, 'exclude_states') and args.exclude_states:
        if 'states' not in filters:
            filters['states'] = {}
        filters['states']['exclude'] = args.exclude_states
    
    return ResourceFilter({'filters': filters})
