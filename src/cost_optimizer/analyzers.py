import boto3
from datetime import datetime, timedelta
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AWSCostAnalyzer:
    def __init__(self, region='us-east-1'):
        self.ec2_client = boto3.client('ec2', region_name=region)
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.region = region
        
    def find_unattached_volumes(self) -> List[Dict]:
        """Find EBS volumes not attached to any instance"""
        logger.info("Analyzing unattached EBS volumes...")
        
        try:
            volumes = self.ec2_client.describe_volumes(
                Filters=[{'Name': 'status', 'Values': ['available']}]
            )
        except Exception as e:
            logger.error(f"Error finding volumes: {e}")
            return []
        
        results = []
        for vol in volumes['Volumes']:
            results.append({
                'resource_type': 'EBS Volume',
                'resource_id': vol['VolumeId'],
                'size_gb': vol['Size'],
                'estimated_monthly_cost': round(vol['Size'] * 0.10, 2),
                'recommendation': f"Delete unused {vol['Size']}GB volume",
                'potential_savings': round(vol['Size'] * 0.10, 2)
            })
        
        logger.info(f"Found {len(results)} unattached volumes")
        return results
    
    def find_unused_elastic_ips(self) -> List[Dict]:
        """Find Elastic IPs not associated with instances"""
        logger.info("Analyzing unused Elastic IPs...")
        
        try:
            addresses = self.ec2_client.describe_addresses()
        except Exception as e:
            logger.error(f"Error finding EIPs: {e}")
            return []
        
        results = []
        for addr in addresses['Addresses']:
            if 'InstanceId' not in addr:
                results.append({
                    'resource_type': 'Elastic IP',
                    'resource_id': addr['PublicIp'],
                    'allocation_id': addr.get('AllocationId', 'N/A'),
                    'estimated_monthly_cost': 3.60,
                    'recommendation': 'Release unused Elastic IP',
                    'potential_savings': 3.60
                })
        
        logger.info(f"Found {len(results)} unused Elastic IPs")
        return results
    
    def find_idle_instances(self) -> List[Dict]:
        """Find EC2 instances with low CPU utilization"""
        logger.info("Analyzing idle EC2 instances...")
        
        try:
            instances = self.ec2_client.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['running']}]
            )
        except Exception as e:
            logger.error(f"Error finding instances: {e}")
            return []
        
        results = []
        for reservation in instances['Reservations']:
            for instance in reservation['Instances']:
                instance_id = instance['InstanceId']
                instance_type = instance['InstanceType']
                
                end_time = datetime.utcnow()
                start_time = end_time - timedelta(days=7)
                
                try:
                    metrics = self.cloudwatch.get_metric_statistics(
                        Namespace='AWS/EC2',
                        MetricName='CPUUtilization',
                        Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                        StartTime=start_time,
                        EndTime=end_time,
                        Period=86400,
                        Statistics=['Average']
                    )
                    
                    if metrics['Datapoints']:
                        avg_cpu = sum(d['Average'] for d in metrics['Datapoints']) / len(metrics['Datapoints'])
                        
                        if avg_cpu < 5:
                            results.append({
                                'resource_type': 'EC2 Instance',
                                'resource_id': instance_id,
                                'instance_type': instance_type,
                                'avg_cpu_7days': round(avg_cpu, 2),
                                'recommendation': 'Consider stopping or downsizing',
                                'estimated_monthly_cost': self._estimate_cost(instance_type),
                                'potential_savings': self._estimate_cost(instance_type)
                            })
                except Exception as e:
                    logger.warning(f"Could not get metrics for {instance_id}: {e}")
        
        logger.info(f"Found {len(results)} idle instances")
        return results
    
    def find_old_snapshots(self, days=90) -> List[Dict]:
        """Find EBS snapshots older than specified days"""
        logger.info(f"Analyzing snapshots older than {days} days...")
        
        try:
            snapshots = self.ec2_client.describe_snapshots(OwnerIds=['self'])
        except Exception as e:
            logger.error(f"Error finding snapshots: {e}")
            return []
        
        if not snapshots['Snapshots']:
            return []
            
        cutoff_date = datetime.now(snapshots['Snapshots'][0]['StartTime'].tzinfo) - timedelta(days=days)
        
        results = []
        for snap in snapshots['Snapshots']:
            if snap['StartTime'] < cutoff_date:
                age = (datetime.now(snap['StartTime'].tzinfo) - snap['StartTime']).days
                results.append({
                    'resource_type': 'EBS Snapshot',
                    'resource_id': snap['SnapshotId'],
                    'size_gb': snap['VolumeSize'],
                    'age_days': age,
                    'estimated_monthly_cost': round(snap['VolumeSize'] * 0.05, 2),
                    'recommendation': f'Consider deleting {age}-day old snapshot',
                    'potential_savings': round(snap['VolumeSize'] * 0.05, 2)
                })
        
        logger.info(f"Found {len(results)} old snapshots")
        return results
    
    def _estimate_cost(self, instance_type: str) -> float:
        """Estimate monthly instance cost"""
        cost_map = {
            't2.micro': 8.5, 't2.small': 17, 't2.medium': 34,
            't3.micro': 7.5, 't3.small': 15, 't3.medium': 30,
            't3.large': 60, 't3.xlarge': 120,
            'm5.large': 70, 'm5.xlarge': 140, 'm5.2xlarge': 280
        }
        return cost_map.get(instance_type, 50)
    
    def run_full_analysis(self) -> Dict:
        """Run all analysis checks"""
        logger.info("Starting full AWS cost analysis...")
        
        findings = {
            'unattached_volumes': self.find_unattached_volumes(),
            'unused_eips': self.find_unused_elastic_ips(),
            'idle_instances': self.find_idle_instances(),
            'old_snapshots': self.find_old_snapshots()
        }
        
        total_savings = 0
        total_findings = 0
        for category, items in findings.items():
            for item in items:
                total_savings += item.get('potential_savings', 0)
                total_findings += 1
        
        findings['summary'] = {
            'total_findings': total_findings,
            'total_potential_monthly_savings': round(total_savings, 2),
            'total_potential_annual_savings': round(total_savings * 12, 2),
            'analysis_date': datetime.utcnow().isoformat(),
            'region': self.region
        }
        
        logger.info(f"Analysis complete. Found {total_findings} opportunities")
        logger.info(f"Potential annual savings: ${round(total_savings * 12, 2)}")
        
        return findings
