"""
SageMaker Resource Cleanup Module

Handles cleanup of:
- SageMaker Notebook Instances
- SageMaker Endpoints
- SageMaker Endpoint Configurations
- SageMaker Models
- SageMaker Training Jobs
- SageMaker Processing Jobs
- SageMaker Transform Jobs
- SageMaker Pipelines
- SageMaker Experiments
- SageMaker Feature Groups
"""

import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from .base_cleanup import BaseCleanup

logger = logging.getLogger(__name__)

class SageMakerCleanup(BaseCleanup):
    """SageMaker resource cleanup implementation"""
    
    def get_resource_type(self) -> str:
        return "SageMaker"
    
    def get_resources(self, region: str, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker resources to clean up"""
        sagemaker = self.get_client('sagemaker', region)
        resources = []
        
        try:
            # Get notebook instances
            if not resource_ids or any(not rid.startswith(('endpoint-', 'endpoint-config-', 'model-', 'job-', 'pipeline-', 'experiment-', 'feature-group-')) for rid in resource_ids):
                notebooks = self._get_notebook_instances(sagemaker, resource_ids)
                resources.extend(notebooks)
            
            # Get endpoints
            if not resource_ids or any(rid.startswith('endpoint-') for rid in resource_ids):
                endpoints = self._get_endpoints(sagemaker, resource_ids)
                resources.extend(endpoints)
            
            # Get endpoint configurations
            if not resource_ids or any(rid.startswith('endpoint-config-') for rid in resource_ids):
                endpoint_configs = self._get_endpoint_configurations(sagemaker, resource_ids)
                resources.extend(endpoint_configs)
            
            # Get models
            if not resource_ids or any(rid.startswith('model-') for rid in resource_ids):
                models = self._get_models(sagemaker, resource_ids)
                resources.extend(models)
            
            # Get training jobs
            if not resource_ids or any(rid.startswith('job-') for rid in resource_ids):
                training_jobs = self._get_training_jobs(sagemaker, resource_ids)
                resources.extend(training_jobs)
            
            # Get processing jobs
            if not resource_ids or any(rid.startswith('job-') for rid in resource_ids):
                processing_jobs = self._get_processing_jobs(sagemaker, resource_ids)
                resources.extend(processing_jobs)
            
            # Get transform jobs
            if not resource_ids or any(rid.startswith('job-') for rid in resource_ids):
                transform_jobs = self._get_transform_jobs(sagemaker, resource_ids)
                resources.extend(transform_jobs)
            
            # Get pipelines
            if not resource_ids or any(rid.startswith('pipeline-') for rid in resource_ids):
                pipelines = self._get_pipelines(sagemaker, resource_ids)
                resources.extend(pipelines)
            
            # Get experiments
            if not resource_ids or any(rid.startswith('experiment-') for rid in resource_ids):
                experiments = self._get_experiments(sagemaker, resource_ids)
                resources.extend(experiments)
            
            # Get feature groups
            if not resource_ids or any(rid.startswith('feature-group-') for rid in resource_ids):
                feature_groups = self._get_feature_groups(sagemaker, resource_ids)
                resources.extend(feature_groups)
            
        except Exception as e:
            logger.error(f"Failed to get SageMaker resources: {e}")
        
        return resources
    
    def _get_notebook_instances(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker notebook instances"""
        try:
            if resource_ids:
                notebook_names = [rid for rid in resource_ids if not rid.startswith(('endpoint-', 'endpoint-config-', 'model-', 'job-', 'pipeline-', 'experiment-', 'feature-group-'))]
                if notebook_names:
                    response = sagemaker.describe_notebook_instance(NotebookInstanceName=notebook_names[0])
                    notebooks = [response]
                else:
                    return []
            else:
                response = sagemaker.list_notebook_instances()
                notebooks = response.get('NotebookInstances', [])
            
            result = []
            for notebook in notebooks:
                result.append({
                    'Type': 'notebook_instance',
                    'NotebookInstanceName': notebook['NotebookInstanceName'],
                    'NotebookInstanceArn': notebook['NotebookInstanceArn'],
                    'NotebookInstanceStatus': notebook['NotebookInstanceStatus'],
                    'InstanceType': notebook['InstanceType'],
                    'CreationTime': notebook['CreationTime'],
                    'LastModifiedTime': notebook['LastModifiedTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get notebook instances: {e}")
            return []
    
    def _get_endpoints(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker endpoints"""
        try:
            if resource_ids:
                endpoint_names = [rid for rid in resource_ids if rid.startswith('endpoint-')]
                if endpoint_names:
                    response = sagemaker.describe_endpoint(EndpointName=endpoint_names[0])
                    endpoints = [response]
                else:
                    return []
            else:
                response = sagemaker.list_endpoints()
                endpoints = response.get('Endpoints', [])
            
            result = []
            for endpoint in endpoints:
                result.append({
                    'Type': 'endpoint',
                    'EndpointName': endpoint['EndpointName'],
                    'EndpointArn': endpoint['EndpointArn'],
                    'EndpointStatus': endpoint['EndpointStatus'],
                    'CreationTime': endpoint['CreationTime'],
                    'LastModifiedTime': endpoint['LastModifiedTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get endpoints: {e}")
            return []
    
    def _get_endpoint_configurations(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker endpoint configurations"""
        try:
            if resource_ids:
                config_names = [rid for rid in resource_ids if rid.startswith('endpoint-config-')]
                if config_names:
                    response = sagemaker.describe_endpoint_config(EndpointConfigName=config_names[0])
                    configs = [response]
                else:
                    return []
            else:
                response = sagemaker.list_endpoint_configs()
                configs = response.get('EndpointConfigs', [])
            
            result = []
            for config in configs:
                result.append({
                    'Type': 'endpoint_configuration',
                    'EndpointConfigName': config['EndpointConfigName'],
                    'EndpointConfigArn': config['EndpointConfigArn'],
                    'CreationTime': config['CreationTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get endpoint configurations: {e}")
            return []
    
    def _get_models(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker models"""
        try:
            if resource_ids:
                model_names = [rid for rid in resource_ids if rid.startswith('model-')]
                if model_names:
                    response = sagemaker.describe_model(ModelName=model_names[0])
                    models = [response]
                else:
                    return []
            else:
                response = sagemaker.list_models()
                models = response.get('Models', [])
            
            result = []
            for model in models:
                result.append({
                    'Type': 'model',
                    'ModelName': model['ModelName'],
                    'ModelArn': model['ModelArn'],
                    'CreationTime': model['CreationTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get models: {e}")
            return []
    
    def _get_training_jobs(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker training jobs"""
        try:
            if resource_ids:
                job_names = [rid for rid in resource_ids if rid.startswith('job-')]
                if job_names:
                    response = sagemaker.describe_training_job(TrainingJobName=job_names[0])
                    jobs = [response]
                else:
                    return []
            else:
                response = sagemaker.list_training_jobs()
                jobs = response.get('TrainingJobSummaries', [])
            
            result = []
            for job in jobs:
                result.append({
                    'Type': 'training_job',
                    'TrainingJobName': job['TrainingJobName'],
                    'TrainingJobArn': job['TrainingJobArn'],
                    'TrainingJobStatus': job['TrainingJobStatus'],
                    'CreationTime': job['CreationTime'],
                    'TrainingEndTime': job.get('TrainingEndTime')
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get training jobs: {e}")
            return []
    
    def _get_processing_jobs(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker processing jobs"""
        try:
            if resource_ids:
                job_names = [rid for rid in resource_ids if rid.startswith('job-')]
                if job_names:
                    response = sagemaker.describe_processing_job(ProcessingJobName=job_names[0])
                    jobs = [response]
                else:
                    return []
            else:
                response = sagemaker.list_processing_jobs()
                jobs = response.get('ProcessingJobSummaries', [])
            
            result = []
            for job in jobs:
                result.append({
                    'Type': 'processing_job',
                    'ProcessingJobName': job['ProcessingJobName'],
                    'ProcessingJobArn': job['ProcessingJobArn'],
                    'ProcessingJobStatus': job['ProcessingJobStatus'],
                    'CreationTime': job['CreationTime'],
                    'ProcessingEndTime': job.get('ProcessingEndTime')
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get processing jobs: {e}")
            return []
    
    def _get_transform_jobs(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker transform jobs"""
        try:
            if resource_ids:
                job_names = [rid for rid in resource_ids if rid.startswith('job-')]
                if job_names:
                    response = sagemaker.describe_transform_job(TransformJobName=job_names[0])
                    jobs = [response]
                else:
                    return []
            else:
                response = sagemaker.list_transform_jobs()
                jobs = response.get('TransformJobSummaries', [])
            
            result = []
            for job in jobs:
                result.append({
                    'Type': 'transform_job',
                    'TransformJobName': job['TransformJobName'],
                    'TransformJobArn': job['TransformJobArn'],
                    'TransformJobStatus': job['TransformJobStatus'],
                    'CreationTime': job['CreationTime'],
                    'TransformEndTime': job.get('TransformEndTime')
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get transform jobs: {e}")
            return []
    
    def _get_pipelines(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker pipelines"""
        try:
            if resource_ids:
                pipeline_names = [rid for rid in resource_ids if rid.startswith('pipeline-')]
                if pipeline_names:
                    response = sagemaker.describe_pipeline(PipelineName=pipeline_names[0])
                    pipelines = [response]
                else:
                    return []
            else:
                response = sagemaker.list_pipelines()
                pipelines = response.get('PipelineSummaries', [])
            
            result = []
            for pipeline in pipelines:
                result.append({
                    'Type': 'pipeline',
                    'PipelineName': pipeline['PipelineName'],
                    'PipelineArn': pipeline['PipelineArn'],
                    'PipelineStatus': pipeline['PipelineStatus'],
                    'CreationTime': pipeline['CreationTime'],
                    'LastModifiedTime': pipeline['LastModifiedTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get pipelines: {e}")
            return []
    
    def _get_experiments(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker experiments"""
        try:
            if resource_ids:
                experiment_names = [rid for rid in resource_ids if rid.startswith('experiment-')]
                if experiment_names:
                    response = sagemaker.describe_experiment(ExperimentName=experiment_names[0])
                    experiments = [response]
                else:
                    return []
            else:
                response = sagemaker.list_experiments()
                experiments = response.get('ExperimentSummaries', [])
            
            result = []
            for experiment in experiments:
                result.append({
                    'Type': 'experiment',
                    'ExperimentName': experiment['ExperimentName'],
                    'ExperimentArn': experiment['ExperimentArn'],
                    'CreationTime': experiment['CreationTime'],
                    'LastModifiedTime': experiment['LastModifiedTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get experiments: {e}")
            return []
    
    def _get_feature_groups(self, sagemaker, resource_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get SageMaker feature groups"""
        try:
            if resource_ids:
                fg_names = [rid for rid in resource_ids if rid.startswith('feature-group-')]
                if fg_names:
                    response = sagemaker.describe_feature_group(FeatureGroupName=fg_names[0])
                    feature_groups = [response]
                else:
                    return []
            else:
                response = sagemaker.list_feature_groups()
                feature_groups = response.get('FeatureGroupSummaries', [])
            
            result = []
            for fg in feature_groups:
                result.append({
                    'Type': 'feature_group',
                    'FeatureGroupName': fg['FeatureGroupName'],
                    'FeatureGroupArn': fg['FeatureGroupArn'],
                    'FeatureGroupStatus': fg['FeatureGroupStatus'],
                    'CreationTime': fg['CreationTime']
                })
            
            return result
            
        except ClientError as e:
            logger.error(f"Failed to get feature groups: {e}")
            return []
    
    def get_resource_id(self, resource: Dict[str, Any]) -> str:
        """Extract resource ID from resource object"""
        resource_type = resource['Type']
        
        if resource_type == 'notebook_instance':
            return resource['NotebookInstanceName']
        elif resource_type == 'endpoint':
            return resource['EndpointName']
        elif resource_type == 'endpoint_configuration':
            return resource['EndpointConfigName']
        elif resource_type == 'model':
            return resource['ModelName']
        elif resource_type in ['training_job', 'processing_job', 'transform_job']:
            return resource[f'{resource_type.split("_")[0].title()}JobName']
        elif resource_type == 'pipeline':
            return resource['PipelineName']
        elif resource_type == 'experiment':
            return resource['ExperimentName']
        elif resource_type == 'feature_group':
            return resource['FeatureGroupName']
        else:
            return str(resource.get('id', 'unknown'))
    
    def handle_protection_removal(self, resource_type: str, resource_id: str, region: str = None) -> bool:
        """Handle removal of protection mechanisms before deletion"""
        try:
            sagemaker = self.get_client('sagemaker', region)
            
            if resource_type == 'notebook_instance':
                # Stop notebook instance if running
                try:
                    response = sagemaker.describe_notebook_instance(NotebookInstanceName=resource_id)
                    if response['NotebookInstanceStatus'] in ['InService', 'Updating']:
                        sagemaker.stop_notebook_instance(NotebookInstanceName=resource_id)
                        logger.info(f"Stopped notebook instance {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not stop notebook instance {resource_id}: {e}")
            
            elif resource_type == 'endpoint':
                # Delete endpoint
                try:
                    sagemaker.delete_endpoint(EndpointName=resource_id)
                    logger.info(f"Deleted endpoint {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not delete endpoint {resource_id}: {e}")
            
            elif resource_type in ['training_job', 'processing_job', 'transform_job']:
                # Stop job if running
                try:
                    if resource_type == 'training_job':
                        response = sagemaker.describe_training_job(TrainingJobName=resource_id)
                        if response['TrainingJobStatus'] in ['InProgress', 'Stopping']:
                            sagemaker.stop_training_job(TrainingJobName=resource_id)
                            logger.info(f"Stopped training job {resource_id}")
                    elif resource_type == 'processing_job':
                        response = sagemaker.describe_processing_job(ProcessingJobName=resource_id)
                        if response['ProcessingJobStatus'] in ['InProgress', 'Stopping']:
                            sagemaker.stop_processing_job(ProcessingJobName=resource_id)
                            logger.info(f"Stopped processing job {resource_id}")
                    elif resource_type == 'transform_job':
                        response = sagemaker.describe_transform_job(TransformJobName=resource_id)
                        if response['TransformJobStatus'] in ['InProgress', 'Stopping']:
                            sagemaker.stop_transform_job(TransformJobName=resource_id)
                            logger.info(f"Stopped transform job {resource_id}")
                except ClientError as e:
                    logger.warning(f"Could not stop {resource_type} {resource_id}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove protections for {resource_type} {resource_id}: {e}")
            return False
    
    def delete_resource(self, resource: Dict[str, Any], region: str) -> bool:
        """Delete a single SageMaker resource"""
        resource_type = resource['Type']
        resource_id = self.get_resource_id(resource)
        
        def delete_func():
            sagemaker = self.get_client('sagemaker', region)
            
            if resource_type == 'notebook_instance':
                sagemaker.delete_notebook_instance(NotebookInstanceName=resource_id)
                return True
                
            elif resource_type == 'endpoint':
                # Endpoint should already be deleted in protection removal
                return True
                
            elif resource_type == 'endpoint_configuration':
                sagemaker.delete_endpoint_config(EndpointConfigName=resource_id)
                return True
                
            elif resource_type == 'model':
                sagemaker.delete_model(ModelName=resource_id)
                return True
                
            elif resource_type == 'training_job':
                # Training jobs are automatically cleaned up after completion
                return True
                
            elif resource_type == 'processing_job':
                # Processing jobs are automatically cleaned up after completion
                return True
                
            elif resource_type == 'transform_job':
                # Transform jobs are automatically cleaned up after completion
                return True
                
            elif resource_type == 'pipeline':
                sagemaker.delete_pipeline(PipelineName=resource_id)
                return True
                
            elif resource_type == 'experiment':
                sagemaker.delete_experiment(ExperimentName=resource_id)
                return True
                
            elif resource_type == 'feature_group':
                sagemaker.delete_feature_group(FeatureGroupName=resource_id)
                return True
            
            return False
        
        return self.safe_delete(delete_func, resource_type, resource_id, region)
