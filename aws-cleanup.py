#!/usr/bin/env python3
"""
AWS Resource Cleanup Tool

A comprehensive tool for cleaning up AWS resources with support for:
- Single resource deletion
- Multiple resource deletion  
- Full cleanup across regions
- Protection removal before deletion
- Idempotent operations

Usage:
    python aws-cleanup.py <service> <mode> [options]

Services: ec2, ecs, asg, sagemaker, elb, rds, s3, cloudformation
Modes: single, multiple, full
"""

import argparse
import sys
import json
import subprocess
import boto3
from typing import List, Dict, Any, Optional
import logging
from config import load_config
from filters import ResourceFilter, create_filter_from_args

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AWSCleanupTool:
    def __init__(self, region: str = None, dry_run: bool = False, skip_confirmations: bool = False):
        self.region = region
        self.dry_run = dry_run
        self.skip_confirmations = skip_confirmations
        self.session = boto3.Session()
        
    def run_aws_cli(self, command: List[str], capture_output: bool = True) -> Dict[str, Any]:
        """Run AWS CLI command and return parsed JSON output"""
        try:
            if self.region:
                command.extend(['--region', self.region])
            
            logger.debug(f"Running command: {' '.join(command)}")
            
            result = subprocess.run(
                command,
                capture_output=capture_output,
                text=True,
                check=True
            )
            
            if capture_output and result.stdout.strip():
                return json.loads(result.stdout)
            return {}
            
        except subprocess.CalledProcessError as e:
            logger.error(f"AWS CLI command failed: {e}")
            if e.stderr:
                logger.error(f"Error output: {e.stderr}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON output: {e}")
            logger.error(f"Raw output: {result.stdout}")
            raise
    
    def get_all_regions(self) -> List[str]:
        """Get list of all AWS regions"""
        try:
            ec2 = boto3.client('ec2')
            response = ec2.describe_regions()
            return [region['RegionName'] for region in response['Regions']]
        except Exception as e:
            logger.error(f"Failed to get regions: {e}")
            return ['us-east-1']  # fallback
    
    def validate_resource_ids(self, resource_ids: List[str]) -> List[str]:
        """Validate and clean resource IDs"""
        if not resource_ids:
            return []
        
        cleaned_ids = []
        for rid in resource_ids:
            rid = rid.strip()
            if rid:  # Skip empty strings
                cleaned_ids.append(rid)
            else:
                logger.warning("Skipping empty resource ID")
        
        return cleaned_ids
    
    def validate_region(self, region: str) -> str:
        """Validate AWS region format"""
        if not region:
            return 'us-east-1'
        
        # Basic region validation (AWS regions follow pattern: us-east-1, eu-west-1, etc.)
        if len(region.split('-')) >= 3:
            return region
        else:
            logger.warning(f"Invalid region format: {region}, using us-east-1")
            return 'us-east-1'
    
    def confirm_deletion(self, resource_type: str, resource_id: str) -> bool:
        """Ask for confirmation before deletion"""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would delete {resource_type}: {resource_id}")
            return True
        
        if self.skip_confirmations:
            logger.info(f"Auto-confirming deletion of {resource_type}: {resource_id}")
            return True
            
        response = input(f"Delete {resource_type} '{resource_id}'? (y/N): ")
        return response.lower() in ['y', 'yes']
    
    def cleanup_ec2(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up EC2 resources"""
        from cleanup_modules.ec2_cleanup import EC2Cleanup
        ec2_cleanup = EC2Cleanup(self)
        return ec2_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_ecs(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up ECS resources"""
        from cleanup_modules.ecs_cleanup import ECSCleanup
        ecs_cleanup = ECSCleanup(self)
        return ecs_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_asg(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up Auto Scaling Groups"""
        from cleanup_modules.asg_cleanup import ASGCleanup
        asg_cleanup = ASGCleanup(self)
        return asg_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_sagemaker(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up SageMaker resources"""
        from cleanup_modules.sagemaker_cleanup import SageMakerCleanup
        sagemaker_cleanup = SageMakerCleanup(self)
        return sagemaker_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_elb(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up Elastic Load Balancers"""
        from cleanup_modules.elb_cleanup import ELBCleanup
        elb_cleanup = ELBCleanup(self)
        return elb_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_rds(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up RDS resources"""
        from cleanup_modules.rds_cleanup import RDSCleanup
        rds_cleanup = RDSCleanup(self)
        return rds_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_s3(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up S3 buckets"""
        from cleanup_modules.s3_cleanup import S3Cleanup
        s3_cleanup = S3Cleanup(self)
        return s3_cleanup.cleanup(mode, resource_ids, all_regions)
    
    def cleanup_cloudformation(self, mode: str, resource_ids: List[str] = None, all_regions: bool = False):
        """Clean up CloudFormation stacks"""
        from cleanup_modules.cloudformation_cleanup import CloudFormationCleanup
        cf_cleanup = CloudFormationCleanup(self)
        return cf_cleanup.cleanup(mode, resource_ids, all_regions)

def main():
    parser = argparse.ArgumentParser(
        description="AWS Resource Cleanup Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Delete single EC2 instance
  python aws-cleanup.py ec2 single --resource-id i-1234567890abcdef0

  # Delete multiple ECS clusters
  python aws-cleanup.py ecs multiple --resource-ids cluster1,cluster2

  # Full cleanup of all S3 buckets in us-west-2
  python aws-cleanup.py s3 full --region us-west-2

  # Full cleanup of all EC2 instances across all regions
  python aws-cleanup.py ec2 full --all-regions

  # Dry run to see what would be deleted
  python aws-cleanup.py rds full --dry-run
        """
    )
    
    parser.add_argument(
        'service',
        choices=['ec2', 'ecs', 'asg', 'sagemaker', 'elb', 'rds', 's3', 'cloudformation'],
        help='AWS service to clean up'
    )
    
    parser.add_argument(
        'mode',
        choices=['single', 'multiple', 'full'],
        help='Cleanup mode'
    )
    
    parser.add_argument(
        '--resource-id',
        help='Single resource ID (for single mode)'
    )
    
    parser.add_argument(
        '--resource-ids',
        help='Comma-separated list of resource IDs (for multiple mode)'
    )
    
    parser.add_argument(
        '--region',
        help='AWS region (default: us-east-1)'
    )
    
    parser.add_argument(
        '--all-regions',
        action='store_true',
        help='Clean up resources across all regions (for full mode)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be deleted without actually deleting'
    )
    
    parser.add_argument(
        '--yes',
        action='store_true',
        help='Skip confirmation prompts'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--config',
        help='Configuration file path'
    )
    
    parser.add_argument(
        '--create-config',
        action='store_true',
        help='Create a sample configuration file and exit'
    )
    
    # Filtering options
    parser.add_argument(
        '--include-tags',
        nargs='+',
        help='Include resources with these tags (format: key=value or key or value)'
    )
    
    parser.add_argument(
        '--exclude-tags',
        nargs='+',
        help='Exclude resources with these tags (format: key=value or key or value)'
    )
    
    parser.add_argument(
        '--include-names',
        nargs='+',
        help='Include resources matching these name patterns (supports wildcards)'
    )
    
    parser.add_argument(
        '--exclude-names',
        nargs='+',
        help='Exclude resources matching these name patterns (supports wildcards)'
    )
    
    parser.add_argument(
        '--min-age-days',
        type=int,
        help='Only include resources older than this many days'
    )
    
    parser.add_argument(
        '--max-age-days',
        type=int,
        help='Only include resources newer than this many days'
    )
    
    parser.add_argument(
        '--include-states',
        nargs='+',
        help='Only include resources in these states (e.g., running, stopped)'
    )
    
    parser.add_argument(
        '--exclude-states',
        nargs='+',
        help='Exclude resources in these states (e.g., running, stopped)'
    )
    
    args = parser.parse_args()
    
    # Handle create-config option
    if args.create_config:
        config_manager = load_config()
        if config_manager.create_sample_config():
            print("Sample configuration file created: aws-cleanup-config.yaml")
            sys.exit(0)
        else:
            print("Failed to create sample configuration file")
            sys.exit(1)
    
    # Load configuration
    config_manager = load_config(args.config)
    
    # Apply configuration overrides
    if args.verbose or config_manager.get('verbose'):
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Configure logging from config file
    logging_config = config_manager.get_logging_config()
    if logging_config.get('level'):
        logging.getLogger().setLevel(getattr(logging, logging_config['level'].upper()))
    if logging_config.get('format'):
        logging.basicConfig(format=logging_config['format'])
    if logging_config.get('file'):
        file_handler = logging.FileHandler(logging_config['file'])
        file_handler.setFormatter(logging.Formatter(logging_config.get('format', '%(asctime)s - %(levelname)s - %(message)s')))
        logging.getLogger().addHandler(file_handler)
    
    # Validate arguments
    if args.mode == 'single' and not args.resource_id:
        logger.error("--resource-id is required for single mode")
        sys.exit(1)
    
    if args.mode == 'multiple' and not args.resource_ids:
        logger.error("--resource-ids is required for multiple mode")
        sys.exit(1)
    
    if args.mode == 'full' and args.resource_id:
        logger.error("--resource-id not allowed for full mode")
        sys.exit(1)
    
    if args.mode == 'full' and args.resource_ids:
        logger.error("--resource-ids not allowed for full mode")
        sys.exit(1)
    
    # Validate and clean inputs
    temp_tool = AWSCleanupTool()
    validated_region = temp_tool.validate_region(args.region) if args.region else 'us-east-1'
    
    # Create resource filter
    resource_filter = create_filter_from_args(args)
    
    # Initialize cleanup tool
    tool = AWSCleanupTool(region=validated_region, dry_run=args.dry_run, skip_confirmations=args.yes)
    tool.resource_filter = resource_filter
    
    # Parse and validate resource IDs for multiple mode
    resource_ids = None
    if args.mode == 'single':
        if not args.resource_id or not args.resource_id.strip():
            logger.error("Resource ID cannot be empty")
            sys.exit(1)
        resource_ids = [args.resource_id.strip()]
    elif args.mode == 'multiple':
        if not args.resource_ids or not args.resource_ids.strip():
            logger.error("Resource IDs cannot be empty")
            sys.exit(1)
        resource_ids = tool.validate_resource_ids([rid.strip() for rid in args.resource_ids.split(',')])
        if not resource_ids:
            logger.error("No valid resource IDs provided")
            sys.exit(1)
    
    # Execute cleanup
    try:
        cleanup_method = getattr(tool, f'cleanup_{args.service}')
        result = cleanup_method(
            mode=args.mode,
            resource_ids=resource_ids,
            all_regions=args.all_regions
        )
        
        if result:
            logger.info("Cleanup completed successfully")
        else:
            logger.info("No resources found to clean up")
            
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
