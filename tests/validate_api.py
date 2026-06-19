#!/usr/bin/env python3
"""
Test and validation script for the metadata platform.
This script validates that the API is functioning correctly and that the pipeline
has properly ingested data into the metadata catalog.
"""
import sys
import json
import time
import requests
from typing import Dict, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

API_URL = 'http://localhost:5000'
MAX_RETRIES = 30
RETRY_DELAY = 2

class APIValidator:
    """Validates the metadata platform API."""
    
    def __init__(self, api_url: str):
        self.api_url = api_url
        self.session = requests.Session()
        self.tests_passed = 0
        self.tests_failed = 0
    
    def wait_for_api(self, timeout: int = 60) -> bool:
        """Wait for API to become available."""
        logger.info("Waiting for API to become available...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                response = self.session.get(
                    f'{self.api_url}/health',
                    timeout=5
                )
                if response.status_code == 200:
                    logger.info("API is healthy")
                    return True
            except requests.exceptions.RequestException:
                pass
            
            time.sleep(RETRY_DELAY)
        
        logger.error("API did not become available within timeout")
        return False
    
    def test_health_endpoint(self) -> bool:
        """Test health check endpoint."""
        logger.info("Testing health endpoint...")
        try:
            response = self.session.get(f'{self.api_url}/health', timeout=5)
            if response.status_code == 200:
                logger.info("✓ Health endpoint working")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ Health endpoint returned {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ Health endpoint failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def test_create_job(self) -> Dict[str, Any]:
        """Test job creation."""
        logger.info("Testing job creation...")
        try:
            payload = {
                'job_name': 'test_job',
                'description': 'Test job for validation'
            }
            response = self.session.post(
                f'{self.api_url}/jobs',
                json=payload,
                timeout=5
            )
            
            if response.status_code in [201, 409]:  # 409 means already exists
                job_id = response.json().get('id', 'unknown')
                logger.info(f"✓ Job creation working (Status: {response.status_code})")
                self.tests_passed += 1
                return {'id': job_id, 'status_code': response.status_code}
            else:
                logger.error(f"✗ Job creation failed: {response.status_code}")
                self.tests_failed += 1
                return None
        except Exception as e:
            logger.error(f"✗ Job creation failed: {str(e)}")
            self.tests_failed += 1
            return None
    
    def test_create_dataset(self) -> Dict[str, Any]:
        """Test dataset creation."""
        logger.info("Testing dataset creation...")
        try:
            payload = {
                'name': 'test_dataset',
                'uri': 'file:///test/dataset.csv',
                'description': 'Test dataset for validation',
                'schema': [
                    {'name': 'col1', 'type': 'VARCHAR', 'is_nullable': True},
                    {'name': 'col2', 'type': 'INTEGER', 'is_nullable': False},
                    {'name': 'col3', 'type': 'NUMERIC', 'is_nullable': True}
                ],
                'tags': ['test', 'validation']
            }
            response = self.session.post(
                f'{self.api_url}/datasets',
                json=payload,
                timeout=5
            )
            
            if response.status_code in [201, 409]:
                dataset_id = response.json().get('id', 'unknown')
                logger.info(f"✓ Dataset creation working (Status: {response.status_code})")
                self.tests_passed += 1
                return {'id': dataset_id, 'status_code': response.status_code}
            else:
                logger.error(f"✗ Dataset creation failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                self.tests_failed += 1
                return None
        except Exception as e:
            logger.error(f"✗ Dataset creation failed: {str(e)}")
            self.tests_failed += 1
            return None
    
    def test_get_dataset(self, dataset_id: str) -> bool:
        """Test dataset retrieval."""
        logger.info(f"Testing dataset retrieval (ID: {dataset_id})...")
        try:
            response = self.session.get(
                f'{self.api_url}/datasets/{dataset_id}',
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✓ Dataset retrieval working")
                logger.info(f"  - Dataset name: {data.get('name')}")
                logger.info(f"  - Schema columns: {len(data.get('schema', []))}")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ Dataset retrieval failed: {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ Dataset retrieval failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def test_search_datasets(self, query: str) -> bool:
        """Test dataset search."""
        logger.info(f"Testing dataset search (query: {query})...")
        try:
            response = self.session.get(
                f'{self.api_url}/search',
                params={'q': query},
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                count = data.get('count', 0)
                logger.info(f"✓ Dataset search working ({count} results)")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ Dataset search failed: {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ Dataset search failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def test_create_run(self, job_id: str) -> Dict[str, Any]:
        """Test run creation."""
        logger.info("Testing run creation...")
        try:
            from datetime import datetime
            payload = {
                'job_id': job_id,
                'job_name': 'test_job',
                'start_time': datetime.utcnow().isoformat(),
                'status': 'START'
            }
            response = self.session.post(
                f'{self.api_url}/runs',
                json=payload,
                timeout=5
            )
            
            if response.status_code == 201:
                run_id = response.json().get('id', 'unknown')
                logger.info(f"✓ Run creation working")
                self.tests_passed += 1
                return {'id': run_id}
            else:
                logger.error(f"✗ Run creation failed: {response.status_code}")
                self.tests_failed += 1
                return None
        except Exception as e:
            logger.error(f"✗ Run creation failed: {str(e)}")
            self.tests_failed += 1
            return None
    
    def test_dq_results(self, run_id: str, dataset_id: str) -> bool:
        """Test DQ results persistence."""
        logger.info("Testing DQ results persistence...")
        try:
            payload = [
                {
                    'rule_name': 'test_check_1',
                    'check_type': 'NOT_NULL',
                    'description': 'Test check 1',
                    'dataset_id': dataset_id,
                    'success': True,
                    'observed_value': '0',
                    'success_percentage': 100.0
                },
                {
                    'rule_name': 'test_check_2',
                    'check_type': 'UNIQUE',
                    'description': 'Test check 2',
                    'dataset_id': dataset_id,
                    'success': True,
                    'observed_value': '1000',
                    'success_percentage': 99.5
                }
            ]
            response = self.session.post(
                f'{self.api_url}/runs/{run_id}/dq_results',
                json=payload,
                timeout=5
            )
            
            if response.status_code == 201:
                logger.info(f"✓ DQ results persistence working")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ DQ results persistence failed: {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ DQ results persistence failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def test_openlineage_events(self) -> bool:
        """Test OpenLineage event consumption."""
        logger.info("Testing OpenLineage event consumption...")
        try:
            from datetime import datetime
            event = {
                'eventType': 'START',
                'eventTime': datetime.utcnow().isoformat(),
                'run': {
                    'runId': 'urn:openlineage:run:test-123'
                },
                'job': {
                    'namespace': 'test',
                    'name': 'test_job'
                },
                'inputs': [
                    {'name': 'file:///test/input.csv'}
                ],
                'outputs': [
                    {'name': 'file:///test/output.csv'}
                ]
            }
            response = self.session.post(
                f'{self.api_url}/openlineage/events',
                json=event,
                timeout=5
            )
            
            if response.status_code == 200:
                logger.info(f"✓ OpenLineage event consumption working")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ OpenLineage event consumption failed: {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ OpenLineage event consumption failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def test_lineage_retrieval(self) -> bool:
        """Test lineage retrieval."""
        logger.info("Testing lineage retrieval...")
        try:
            response = self.session.get(
                f'{self.api_url}/lineage/edges',
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                count = data.get('count', 0)
                logger.info(f"✓ Lineage retrieval working ({count} edges)")
                self.tests_passed += 1
                return True
            else:
                logger.error(f"✗ Lineage retrieval failed: {response.status_code}")
                self.tests_failed += 1
                return False
        except Exception as e:
            logger.error(f"✗ Lineage retrieval failed: {str(e)}")
            self.tests_failed += 1
            return False
    
    def run_all_tests(self):
        """Run all validation tests."""
        logger.info("=" * 80)
        logger.info("METADATA PLATFORM - API VALIDATION TESTS")
        logger.info("=" * 80)
        
        # Wait for API
        if not self.wait_for_api():
            logger.error("API is not available. Tests cannot proceed.")
            sys.exit(1)
        
        # Run tests
        self.test_health_endpoint()
        
        job = self.test_create_job()
        if job:
            dataset = self.test_create_dataset()
            if dataset:
                dataset_id = dataset['id']
                self.test_get_dataset(dataset_id)
                self.test_search_datasets('test')
                
                # Test lineage
                self.test_openlineage_events()
                self.test_lineage_retrieval()
                
                # Test runs and DQ
                if job:
                    run = self.test_create_run(job['id'])
                    if run:
                        self.test_dq_results(run['id'], dataset_id)
        
        # Print summary
        logger.info("=" * 80)
        logger.info("TEST SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Tests Passed: {self.tests_passed}")
        logger.info(f"Tests Failed: {self.tests_failed}")
        logger.info(f"Total: {self.tests_passed + self.tests_failed}")
        
        if self.tests_failed == 0:
            logger.info("✓ ALL TESTS PASSED")
            return 0
        else:
            logger.error("✗ SOME TESTS FAILED")
            return 1


def main():
    """Main entry point."""
    validator = APIValidator(API_URL)
    exit_code = validator.run_all_tests()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
