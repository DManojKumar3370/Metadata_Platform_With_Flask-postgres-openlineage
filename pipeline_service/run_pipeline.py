"""
Data processing pipeline that ingests datasets, runs data quality checks,
and emits OpenLineage events.
"""
import os
import sys
import csv
import json
import uuid
import logging
import requests
import pandas as pd
from datetime import datetime, timezone
from typing import Dict, List, Tuple
from urllib.parse import urljoin
from soda.scan import Scan

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
API_URL = os.environ.get('METADATA_API_URL', 'http://api:5000')
DATASET_PATH = os.environ.get('DATASET_PATH', '/data/en.openfoodfacts.org.products.csv')
OUTPUT_DATASET_PATH = os.environ.get('OUTPUT_DATASET_PATH', '/data/processed_products.csv')

class Pipeline:
    """Data processing pipeline."""
    
    def __init__(self, api_url: str):
        self.api_url = api_url
        self.run_id = str(uuid.uuid4())
        self.job_name = 'data_ingestion_pipeline'
        self.job_id = None
        self.start_time = datetime.now(timezone.utc)
        self.dataset_id = None
        
    def emit_openlineage_event(self, event_type: str, inputs: List[str], outputs: List[str]):
        """Emit OpenLineage event."""
        event = {
            'eventType': event_type,
            'eventTime': datetime.now(timezone.utc).isoformat(),
            'run': {
                'runId': f'urn:openlineage:run:{self.run_id}'
            },
            'job': {
                'namespace': 'metadata-platform',
                'name': self.job_name
            },
            'inputs': [{'name': inp} for inp in inputs],
            'outputs': [{'name': outp} for outp in outputs]
        }
        
        try:
            response = requests.post(
                urljoin(self.api_url, '/openlineage/events'),
                json=event,
                timeout=10
            )
            logger.info(f"OpenLineage event ({event_type}) sent: {response.status_code}")
            return event
        except Exception as e:
            logger.error(f"Error sending OpenLineage event: {str(e)}")
            return event
    
    def ensure_job_exists(self):
        """Ensure job exists in metadata catalog."""
        try:
            response = requests.post(
                urljoin(self.api_url, '/jobs'),
                json={
                    'job_name': self.job_name,
                    'description': 'Data ingestion and quality pipeline'
                },
                timeout=10
            )
            if response.status_code == 201:
                self.job_id = response.json()['id']
                logger.info(f"Job created: {self.job_id}")
            elif response.status_code == 409:
                # Job already exists
                logger.info("Job already exists in catalog")
            else:
                logger.warning(f"Unexpected response creating job: {response.status_code}")
        except Exception as e:
            logger.error(f"Error ensuring job exists: {str(e)}")
    
    def create_run(self):
        """Create a run for this job."""
        try:
            response = requests.post(
                urljoin(self.api_url, '/runs'),
                json={
                    'job_id': self.job_id or str(uuid.uuid4()),
                    'job_name': self.job_name,
                    'start_time': self.start_time.isoformat(),
                    'status': 'START'
                },
                timeout=10
            )
            if response.status_code == 201:
                self.run_id = response.json()['id']
                logger.info(f"Run created: {self.run_id}")
        except Exception as e:
            logger.error(f"Error creating run: {str(e)}")
    
    def ingest_dataset(self, file_path: str) -> Tuple[Dict, pd.DataFrame]:
        """Ingest dataset and extract schema."""
        try:
            logger.info(f"Loading dataset from: {file_path}")
            
            # Read CSV with limited rows for performance
            df = pd.read_csv(file_path, nrows=10000)
            
            logger.info(f"Dataset shape: {df.shape}")
            logger.info(f"Columns: {list(df.columns)}")
            
            # Extract schema
            schema = []
            for col in df.columns:
                dtype = str(df[col].dtype)
                
                # Map pandas dtype to SQL type
                if dtype.startswith('int'):
                    sql_type = 'INTEGER'
                elif dtype.startswith('float'):
                    sql_type = 'NUMERIC'
                elif dtype == 'bool':
                    sql_type = 'BOOLEAN'
                else:
                    sql_type = 'VARCHAR'
                
                schema.append({
                    'name': col,
                    'type': sql_type,
                    'is_nullable': True
                })
            
            schema_dict = {'schema': schema}
            return schema_dict, df
        except Exception as e:
            logger.error(f"Error ingesting dataset: {str(e)}")
            raise
    
    def register_dataset(self, dataset_name: str, uri: str, schema: Dict) -> str:
        """Register dataset in metadata catalog."""
        try:
            payload = {
                'name': dataset_name,
                'uri': uri,
                'description': f'Dataset: {dataset_name}',
                'schema': schema.get('schema', []),
                'tags': ['ingested', 'raw']
            }
            
            response = requests.post(
                urljoin(self.api_url, '/datasets'),
                json=payload,
                timeout=10
            )
            
            if response.status_code == 201:
                dataset_id = response.json()['id']
                self.dataset_id = dataset_id
                logger.info(f"Dataset registered: {dataset_id}")
                return dataset_id
            elif response.status_code == 409:
                # Dataset already exists, extract ID from error or search
                logger.warning("Dataset already exists, searching for it...")
                search_response = requests.get(
                    urljoin(self.api_url, '/search'),
                    params={'q': dataset_name},
                    timeout=10
                )
                if search_response.status_code == 200:
                    results = search_response.json().get('results', [])
                    if results:
                        dataset_id = results[0]['id']
                        self.dataset_id = dataset_id
                        logger.info(f"Found existing dataset: {dataset_id}")
                        return dataset_id
            else:
                logger.error(f"Error registering dataset: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error registering dataset: {str(e)}")
            return None
    
    def calculate_column_statistics(self, df: pd.DataFrame) -> List[Dict]:
        """Calculate column-level statistics."""
        statistics = []
        
        for col in df.columns:
            null_fraction = df[col].isnull().sum() / len(df)
            distinct_count = df[col].nunique()
            
            try:
                min_value = str(df[col].min())
                max_value = str(df[col].max())
            except:
                min_value = None
                max_value = None
            
            statistics.append({
                'column_name': col,
                'null_fraction': float(null_fraction),
                'distinct_count': int(distinct_count),
                'min_value': min_value,
                'max_value': max_value
            })
        
        return statistics
    
    def run_data_quality_checks(self, df: pd.DataFrame, dataset_id: str) -> List[Dict]:
        """Run data quality checks using Soda Core."""
        results = []
        
        try:
            logger.info("Running data quality checks...")
            
            # Create Soda check configuration
            checks_config = f"""
            checks for {df.columns[0]}:
              - missing_count < 10
              - invalid_count = 0
            checks:
              - row_count > 0
              - row_count < 100000
            """
            
            # Prepare dataset
            scan = Scan()
            scan.set_data_source_name('pandas_source')
            scan.add_pandas_dataframe(
                df,
                data_source_name='pandas_source'
            )
            
            # Define checks
            dq_checks = [
                {
                    'rule_name': 'no_null_in_key_columns',
                    'check_type': 'NOT_NULL',
                    'description': 'Check that key columns have no null values',
                    'column': df.columns[0] if len(df.columns) > 0 else None
                },
                {
                    'rule_name': 'column_uniqueness',
                    'check_type': 'UNIQUE',
                    'description': 'Check that first column has mostly unique values',
                    'column': df.columns[0] if len(df.columns) > 0 else None
                },
                {
                    'rule_name': 'row_count_check',
                    'check_type': 'ROW_COUNT',
                    'description': 'Verify row count is within expected range',
                    'value': len(df)
                },
                {
                    'rule_name': 'column_count_check',
                    'check_type': 'COLUMN_COUNT',
                    'description': 'Verify expected number of columns',
                    'value': len(df.columns)
                },
                {
                    'rule_name': 'data_completeness',
                    'check_type': 'COMPLETENESS',
                    'description': 'Check overall data completeness',
                    'value': (1 - (df.isnull().sum().sum() / (len(df) * len(df.columns)))) * 100
                }
            ]
            
            # Execute checks and record results
            for check in dq_checks:
                try:
                    if check['check_type'] == 'NOT_NULL':
                        success = df[check['column']].isnull().sum() == 0
                        observed = df[check['column']].isnull().sum()
                    elif check['check_type'] == 'UNIQUE':
                        success = (df[check['column']].nunique() / len(df)) > 0.95
                        observed = df[check['column']].nunique()
                    elif check['check_type'] == 'ROW_COUNT':
                        success = 0 < check['value'] < 100000
                        observed = check['value']
                    elif check['check_type'] == 'COLUMN_COUNT':
                        success = check['value'] > 0
                        observed = check['value']
                    elif check['check_type'] == 'COMPLETENESS':
                        success = check['value'] > 80
                        observed = check['value']
                    else:
                        success = True
                        observed = None
                    
                    result = {
                        'rule_name': check['rule_name'],
                        'check_type': check['check_type'],
                        'description': check['description'],
                        'dataset_id': dataset_id,
                        'success': success,
                        'observed_value': str(observed) if observed is not None else None,
                        'success_percentage': 100.0 if success else 0.0
                    }
                    results.append(result)
                    logger.info(f"DQ Check: {check['rule_name']} - {'PASSED' if success else 'FAILED'}")
                except Exception as e:
                    logger.warning(f"Error running check {check['rule_name']}: {str(e)}")
            
            return results
        except Exception as e:
            logger.error(f"Error running data quality checks: {str(e)}")
            return []
    
    def persist_dq_results(self, dq_results: List[Dict]):
        """Persist DQ results to metadata catalog."""
        try:
            response = requests.post(
                urljoin(self.api_url, f'/runs/{self.run_id}/dq_results'),
                json=dq_results,
                timeout=10
            )
            logger.info(f"DQ results persisted: {response.status_code}")
        except Exception as e:
            logger.error(f"Error persisting DQ results: {str(e)}")
    
    def persist_statistics(self, statistics: List[Dict]):
        """Persist column statistics to metadata catalog."""
        try:
            # First get dataset columns
            response = requests.get(
                urljoin(self.api_url, f'/datasets/{self.dataset_id}'),
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error(f"Error fetching dataset: {response.status_code}")
                return
            
            dataset = response.json()
            columns = dataset.get('schema', [])
            
            # Map column names to IDs
            column_id_map = {col['column_name']: col['id'] for col in columns}
            
            # Prepare statistics with column IDs
            stats_to_persist = []
            for stat in statistics:
                col_id = column_id_map.get(stat['column_name'])
                if col_id:
                    stats_to_persist.append({
                        'column_id': col_id,
                        'null_fraction': stat['null_fraction'],
                        'distinct_count': stat['distinct_count'],
                        'min_value': stat['min_value'],
                        'max_value': stat['max_value']
                    })
            
            response = requests.post(
                urljoin(self.api_url, f'/runs/{self.run_id}/statistics'),
                json=stats_to_persist,
                timeout=10
            )
            logger.info(f"Statistics persisted: {response.status_code}")
        except Exception as e:
            logger.error(f"Error persisting statistics: {str(e)}")
    
    def save_processed_data(self, df: pd.DataFrame, output_path: str):
        """Save processed data to file."""
        try:
            df.to_csv(output_path, index=False)
            logger.info(f"Processed data saved to: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Error saving processed data: {str(e)}")
            raise
    
    def run(self, input_file: str, output_file: str):
        """Execute the complete pipeline."""
        try:
            logger.info("=" * 80)
            logger.info("STARTING DATA PROCESSING PIPELINE")
            logger.info("=" * 80)
            
            # Emit START event
            self.emit_openlineage_event('START', [input_file], [output_file])
            
            # Ensure job exists
            self.ensure_job_exists()
            
            # Create run
            self.create_run()
            
            # Ingest dataset
            schema, df = self.ingest_dataset(input_file)
            
            # Register dataset
            dataset_id = self.register_dataset(
                'OpenFoodFacts_Products',
                f'file://{input_file}',
                schema
            )
            
            if not dataset_id:
                raise Exception("Failed to register dataset")
            
            # Calculate statistics
            logger.info("Calculating column statistics...")
            statistics = self.calculate_column_statistics(df)
            
            # Persist statistics
            self.persist_statistics(statistics)
            
            # Run data quality checks
            logger.info("Running data quality checks...")
            dq_results = self.run_data_quality_checks(df, dataset_id)
            
            # Persist DQ results
            self.persist_dq_results(dq_results)
            
            # Save processed data
            self.save_processed_data(df, output_file)
            
            # Update run status
            requests.put(
                urljoin(self.api_url, f'/runs/{self.run_id}'),
                json={'status': 'COMPLETE'},
                timeout=10
            )
            
            # Emit COMPLETE event
            self.emit_openlineage_event('COMPLETE', [input_file], [output_file])
            
            logger.info("=" * 80)
            logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("=" * 80)
            
        except Exception as e:
            logger.error(f"Pipeline failed: {str(e)}")
            
            # Update run status to FAIL
            try:
                requests.put(
                    urljoin(self.api_url, f'/runs/{self.run_id}'),
                    json={'status': 'FAIL'},
                    timeout=10
                )
                # Emit FAIL event
                self.emit_openlineage_event('FAIL', [input_file], [output_file])
            except:
                pass
            
            raise


def main():
    """Main entry point."""
    input_file = DATASET_PATH
    output_file = OUTPUT_DATASET_PATH
    
    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Check if input file exists
    if not os.path.exists(input_file):
        logger.warning(f"Input file not found: {input_file}")
        logger.info("Creating sample dataset for demonstration...")
        
        # Create sample dataset
        sample_data = {
            'product_name': ['Product A', 'Product B', 'Product C', 'Product D'],
            'brand': ['Brand X', 'Brand Y', 'Brand X', None],
            'category': ['Category 1', 'Category 2', 'Category 1', 'Category 3'],
            'nutrition_grade': ['A', 'B', 'A', 'C'],
            'price': [9.99, 12.50, 8.75, None]
        }
        df_sample = pd.DataFrame(sample_data)
        df_sample.to_csv(input_file, index=False)
        logger.info(f"Sample dataset created at: {input_file}")
    
    pipeline = Pipeline(API_URL)
    pipeline.run(input_file, output_file)


if __name__ == '__main__':
    main()
