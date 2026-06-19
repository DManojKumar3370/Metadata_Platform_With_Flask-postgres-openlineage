# Data Metadata Platform with Flask, Postgres, and OpenLineage

A comprehensive data platform that serves as a central source of truth for data governance, combining metadata cataloging, data quality monitoring, and data lineage tracking.

## Project Overview

This platform is designed to address three critical pillars of modern data governance:

1. **Metadata Catalog**: A comprehensive catalog of data assets with schema, statistics, and discovery capabilities
2. **Data Quality Monitoring**: Integrated data quality checks with Soda Core framework
3. **Data Lineage Tracking**: Full upstream and downstream lineage tracking with OpenLineage integration

## Architecture

### Components

- **PostgreSQL Database**: Stores all metadata, lineage, and data quality information
- **Flask REST API**: RESTful API for metadata operations, dataset discovery, and lineage queries
- **Data Pipeline**: Python-based pipeline for data ingestion, quality checks, and OpenLineage event emission
- **Docker Containers**: All services containerized and orchestrated with docker-compose

### Technology Stack

- **Backend**: Flask, Python 3.11
- **Database**: PostgreSQL 15
- **Data Quality**: Soda Core 3.0
- **Data Lineage**: OpenLineage Python Client
- **Containerization**: Docker & Docker Compose
- **Data Processing**: Pandas

## Project Structure

```
├── api_service/
│   ├── app.py                 # Flask application with all endpoints
│   ├── models.py              # SQLAlchemy ORM models
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile             # API service container
├── pipeline_service/
│   ├── run_pipeline.py        # Data processing pipeline
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile             # Pipeline service container
├── db_init/
│   └── 01_schema.sql          # Database schema initialization
├── tests/
│   └── validate_api.py        # API validation test suite
├── data/                       # Input/output data directory
├── docker-compose.yml         # Service orchestration
├── submission.yml             # Automated evaluation configuration
└── README.md                  # This file
```

## Getting Started

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- 2GB+ available disk space

### Quick Start

1. **Clone the repository**

   ```bash
   cd Metadata_Platform_With_Flask-postgres-openlineage
   ```

2. **Start all services**

   ```bash
   docker-compose up -d
   ```

3. **Verify services are running**

   ```bash
   curl http://localhost:5000/health
   ```

4. **Run the data pipeline**

   ```bash
   docker-compose run --rm pipeline python run_pipeline.py
   ```

5. **Validate the system**
   ```bash
   docker-compose run --rm pipeline python ../tests/validate_api.py
   ```

### Stopping Services

```bash
docker-compose down
```

## API Documentation

### Base URL

```
http://localhost:5000
```

### Authentication

Currently, the API does not require authentication. Production deployments should implement appropriate security measures.

### Response Format

All responses are in JSON format. Successful requests return appropriate HTTP status codes.

### Core Endpoints

#### Health Check

```
GET /health
```

Check if the API is running and database is accessible.

**Response (200 OK):**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000000"
}
```

---

#### Create Dataset

```
POST /datasets
```

Register a new dataset with schema information.

**Request Body:**

```json
{
  "name": "product_data",
  "uri": "file:///data/products.csv",
  "description": "Product catalog dataset",
  "schema": [
    {
      "name": "product_id",
      "type": "INTEGER",
      "is_nullable": false
    },
    {
      "name": "product_name",
      "type": "VARCHAR",
      "is_nullable": true
    }
  ],
  "tags": ["catalog", "products"]
}
```

**Response (201 Created):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Dataset created successfully",
  "dataset": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "product_data",
    "uri": "file:///data/products.csv",
    "description": "Product catalog dataset",
    "created_at": "2024-01-15T10:30:00.000000",
    "last_modified_at": "2024-01-15T10:30:00.000000",
    "tags": ["catalog", "products"],
    "schema": [...]
  }
}
```

**Error Responses:**

- `400 Bad Request`: Missing required fields
- `409 Conflict`: Dataset with same URI already exists

---

#### Get Dataset Metadata

```
GET /datasets/{dataset_id}
```

Retrieve complete metadata profile for a dataset including schema, statistics, recent runs, and data quality results.

**Parameters:**

- `dataset_id` (path): UUID of the dataset

**Response (200 OK):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "product_data",
  "uri": "file:///data/products.csv",
  "description": "Product catalog dataset",
  "created_at": "2024-01-15T10:30:00.000000",
  "last_modified_at": "2024-01-15T10:30:00.000000",
  "tags": ["catalog"],
  "schema": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "column_name": "product_id",
      "data_type": "INTEGER",
      "is_nullable": false
    }
  ],
  "latest_statistics": [...],
  "data_quality_results": [...],
  "recent_runs": [...]
}
```

**Error Responses:**

- `404 Not Found`: Dataset does not exist

---

#### Get Dataset Lineage

```
GET /datasets/{dataset_id}/lineage?direction=both
```

Retrieve upstream and downstream lineage for a dataset.

**Parameters:**

- `dataset_id` (path): UUID of the dataset
- `direction` (query): `upstream`, `downstream`, or `both` (default: `both`)

**Response (200 OK):**

```json
{
  "source_dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "upstream": [
    {
      "edge": {
        "id": "550e8400-e29b-41d4-a716-446655440002",
        "source_dataset_id": "550e8400-e29b-41d4-a716-446655440003",
        "target_dataset_id": "550e8400-e29b-41d4-a716-446655440000",
        "job_id": "550e8400-e29b-41d4-a716-446655440004",
        "run_id": "550e8400-e29b-41d4-a716-446655440005",
        "edge_type": "INPUT_TO_OUTPUT"
      },
      "dataset": {...},
      "job_id": "550e8400-e29b-41d4-a716-446655440004",
      "run_id": "550e8400-e29b-41d4-a716-446655440005"
    }
  ],
  "downstream": []
}
```

---

#### Search Datasets

```
GET /search?q={query}&tag={tag}
```

Search datasets by name, description, or tags.

**Parameters:**

- `q` (query): Search query for dataset name/description
- `tag` (query): Search by tag

**Response (200 OK):**

```json
{
  "count": 2,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "product_data",
      "uri": "file:///data/products.csv",
      "description": "Product catalog",
      "tags": ["catalog", "products"]
    }
  ]
}
```

---

#### Create Job

```
POST /jobs
```

Register a new data processing job.

**Request Body:**

```json
{
  "job_name": "data_ingestion_job",
  "description": "Ingests raw product data"
}
```

**Response (201 Created):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440006",
  "message": "Job created successfully",
  "job": {
    "id": "550e8400-e29b-41d4-a716-446655440006",
    "job_name": "data_ingestion_job",
    "description": "Ingests raw product data",
    "created_at": "2024-01-15T10:30:00.000000"
  }
}
```

---

#### Create Run

```
POST /runs
```

Record execution of a job.

**Request Body:**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440006",
  "job_name": "data_ingestion_job",
  "start_time": "2024-01-15T10:30:00.000000",
  "status": "START"
}
```

**Response (201 Created):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440007",
  "message": "Run created successfully",
  "run": {
    "id": "550e8400-e29b-41d4-a716-446655440007",
    "job_id": "550e8400-e29b-41d4-a716-446655440006",
    "job_name": "data_ingestion_job",
    "start_time": "2024-01-15T10:30:00.000000",
    "end_time": null,
    "status": "START",
    "created_at": "2024-01-15T10:30:00.000000"
  }
}
```

---

#### Update Run

```
PUT /runs/{run_id}
```

Update run status (mark as complete or failed).

**Request Body:**

```json
{
  "status": "COMPLETE",
  "end_time": "2024-01-15T10:35:00.000000"
}
```

**Response (200 OK):**

```json
{
  "message": "Run updated successfully",
  "run": {...}
}
```

---

#### Add Column Statistics

```
POST /runs/{run_id}/statistics
```

Add column-level statistics for a run.

**Request Body:**

```json
[
  {
    "column_id": "550e8400-e29b-41d4-a716-446655440001",
    "null_fraction": 0.0234,
    "distinct_count": 1000,
    "min_value": "1",
    "max_value": "9999"
  }
]
```

**Response (201 Created):**

```json
{
  "message": "Statistics added successfully"
}
```

---

#### Add Data Quality Results

```
POST /runs/{run_id}/dq_results
```

Store data quality check results.

**Request Body:**

```json
[
  {
    "rule_name": "no_nulls_in_id",
    "check_type": "NOT_NULL",
    "description": "Product ID should not have nulls",
    "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
    "success": true,
    "observed_value": "0",
    "expected_value": "0",
    "success_percentage": 100.0
  }
]
```

**Response (201 Created):**

```json
{
  "message": "Data quality results added successfully"
}
```

---

#### Consume OpenLineage Events

```
POST /openlineage/events
```

Ingest OpenLineage-compliant events to populate lineage information.

**Request Body:**

```json
{
  "eventType": "START",
  "eventTime": "2024-01-15T10:30:00.000000Z",
  "run": {
    "runId": "urn:openlineage:run:550e8400-e29b-41d4-a716-446655440007"
  },
  "job": {
    "namespace": "metadata-platform",
    "name": "data_ingestion_job"
  },
  "inputs": [
    {
      "name": "file:///data/raw_products.csv"
    }
  ],
  "outputs": [
    {
      "name": "file:///data/processed_products.csv"
    }
  ]
}
```

**Response (200 OK):**

```json
{
  "message": "OpenLineage event processed successfully",
  "event_type": "START",
  "run_id": "550e8400-e29b-41d4-a716-446655440007",
  "job_name": "data_ingestion_job"
}
```

---

#### Get Lineage Edges

```
GET /lineage/edges
```

Retrieve all lineage relationships in the system.

**Response (200 OK):**

```json
{
  "count": 5,
  "edges": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "source_dataset_id": "550e8400-e29b-41d4-a716-446655440003",
      "target_dataset_id": "550e8400-e29b-41d4-a716-446655440000",
      "job_id": "550e8400-e29b-41d4-a716-446655440006",
      "run_id": "550e8400-e29b-41d4-a716-446655440007",
      "edge_type": "INPUT_TO_OUTPUT",
      "created_at": "2024-01-15T10:30:00.000000"
    }
  ]
}
```

## Database Schema

### Core Tables

#### datasets

Stores information about each dataset.

| Column           | Type         | Constraints               |
| ---------------- | ------------ | ------------------------- |
| id               | UUID         | PRIMARY KEY               |
| name             | VARCHAR(255) | NOT NULL                  |
| uri              | TEXT         | NOT NULL, UNIQUE          |
| description      | TEXT         |                           |
| created_at       | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |
| last_modified_at | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### columns

Schema information for datasets.

| Column      | Type         | Constraints               |
| ----------- | ------------ | ------------------------- |
| id          | UUID         | PRIMARY KEY               |
| dataset_id  | UUID         | FOREIGN KEY (datasets.id) |
| column_name | VARCHAR(255) | NOT NULL                  |
| data_type   | VARCHAR(100) | NOT NULL                  |
| is_nullable | BOOLEAN      | DEFAULT TRUE              |
| created_at  | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### jobs

Data processing jobs.

| Column      | Type         | Constraints               |
| ----------- | ------------ | ------------------------- |
| id          | UUID         | PRIMARY KEY               |
| job_name    | VARCHAR(255) | NOT NULL, UNIQUE          |
| description | TEXT         |                           |
| created_at  | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### runs

Job execution records.

| Column     | Type         | Constraints               |
| ---------- | ------------ | ------------------------- |
| id         | UUID         | PRIMARY KEY               |
| job_id     | UUID         | FOREIGN KEY (jobs.id)     |
| job_name   | VARCHAR(255) | NOT NULL                  |
| start_time | TIMESTAMP    | NOT NULL                  |
| end_time   | TIMESTAMP    |                           |
| status     | VARCHAR(50)  | DEFAULT 'START'           |
| created_at | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### column_statistics

Column-level statistics for each run.

| Column         | Type         | Constraints               |
| -------------- | ------------ | ------------------------- |
| id             | UUID         | PRIMARY KEY               |
| column_id      | UUID         | FOREIGN KEY (columns.id)  |
| run_id         | UUID         | FOREIGN KEY (runs.id)     |
| null_fraction  | NUMERIC(5,4) |                           |
| distinct_count | INTEGER      |                           |
| min_value      | TEXT         |                           |
| max_value      | TEXT         |                           |
| created_at     | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### data_quality_checks

Data quality rule definitions.

| Column      | Type         | Constraints               |
| ----------- | ------------ | ------------------------- |
| id          | UUID         | PRIMARY KEY               |
| rule_name   | VARCHAR(255) | NOT NULL                  |
| description | TEXT         |                           |
| dataset_id  | UUID         | FOREIGN KEY (datasets.id) |
| check_type  | VARCHAR(100) | NOT NULL                  |
| created_at  | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP |

#### data_quality_results

Data quality check execution results.

| Column             | Type         | Constraints                          |
| ------------------ | ------------ | ------------------------------------ |
| id                 | UUID         | PRIMARY KEY                          |
| check_id           | UUID         | FOREIGN KEY (data_quality_checks.id) |
| run_id             | UUID         | FOREIGN KEY (runs.id)                |
| dataset_id         | UUID         | FOREIGN KEY (datasets.id)            |
| success            | BOOLEAN      | NOT NULL                             |
| observed_value     | TEXT         |                                      |
| expected_value     | TEXT         |                                      |
| success_percentage | NUMERIC(5,2) |                                      |
| created_at         | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP            |

#### lineage_edges

Lineage graph representation.

| Column            | Type        | Constraints               |
| ----------------- | ----------- | ------------------------- |
| id                | UUID        | PRIMARY KEY               |
| source_dataset_id | UUID        | FOREIGN KEY (datasets.id) |
| target_dataset_id | UUID        | FOREIGN KEY (datasets.id) |
| job_id            | UUID        | FOREIGN KEY (jobs.id)     |
| run_id            | UUID        | FOREIGN KEY (runs.id)     |
| edge_type         | VARCHAR(50) | DEFAULT 'INPUT_TO_OUTPUT' |
| created_at        | TIMESTAMP   | DEFAULT CURRENT_TIMESTAMP |

## Data Processing Pipeline

The pipeline (`run_pipeline.py`) performs the following operations:

1. **Data Ingestion**: Loads CSV data (supports OpenFoodFacts or custom datasets)
2. **Schema Extraction**: Automatically infers schema from data
3. **Dataset Registration**: Registers dataset and schema in metadata catalog
4. **Statistics Calculation**: Computes column-level statistics
5. **Data Quality Checks**: Runs 5 distinct DQ checks:
   - `no_null_in_key_columns`: Verifies no nulls in key columns
   - `column_uniqueness`: Checks column uniqueness
   - `row_count_check`: Validates row count
   - `column_count_check`: Validates column count
   - `data_completeness`: Measures overall completeness
6. **DQ Result Persistence**: Stores results in metadata catalog
7. **OpenLineage Events**: Emits START, COMPLETE, and FAIL events

## Development

### Local Setup

1. **Install Python dependencies**

   ```bash
   pip install -r api_service/requirements.txt
   pip install -r pipeline_service/requirements.txt
   ```

2. **Set environment variables**

   ```bash
   export DATABASE_URL=postgresql://user:password@localhost:5432/metadata_db
   export METADATA_API_URL=http://localhost:5000
   export FLASK_ENV=development
   ```

3. **Run API locally**

   ```bash
   cd api_service
   python app.py
   ```

4. **Run pipeline locally**
   ```bash
   cd pipeline_service
   python run_pipeline.py
   ```

### Adding Custom Data Quality Checks

Edit `pipeline_service/run_pipeline.py` in the `run_data_quality_checks()` method:

```python
dq_checks = [
    {
        'rule_name': 'your_check_name',
        'check_type': 'YOUR_TYPE',
        'description': 'Check description',
        'column': 'column_name'  # if applicable
    }
]
```

## Troubleshooting

### API not accessible

- Check if services are running: `docker-compose ps`
- View logs: `docker-compose logs api`

### Database connection errors

- Ensure database is healthy: `docker-compose logs db`
- Reset database: `docker-compose down -v` then `docker-compose up`

### Pipeline fails

- Check pipeline logs: `docker-compose logs pipeline`
- Verify METADATA_API_URL is correct
- Ensure input dataset exists or will be created

## Performance Considerations

1. **Database Indexing**: Key columns are indexed for fast queries
2. **Query Optimization**: Efficient joins for lineage queries
3. **Pagination**: Implement for large result sets in production
4. **Caching**: Consider Redis for frequently accessed metadata

## Security Recommendations

1. **Authentication**: Implement JWT or OAuth2
2. **Authorization**: Add RBAC for sensitive operations
3. **Input Validation**: All inputs are validated
4. **SQL Injection**: Protected via SQLAlchemy ORM
5. **HTTPS**: Use in production deployments
6. **Secrets Management**: Use environment variables for credentials

## Future Enhancements

- [ ] Web UI for metadata exploration
- [ ] Advanced lineage visualization
- [ ] Data profiling capabilities
- [ ] Automated data discovery
- [ ] ML-based data quality predictions
- [ ] Webhook support for real-time notifications
- [ ] Multi-tenancy support
- [ ] Data governance policies engine

## Contributing

Contributions are welcome! Please follow these guidelines:

- Write clear commit messages
- Add tests for new features
- Update documentation
- Follow Python PEP 8 standards

## License

This project is provided as-is for educational and evaluation purposes.

## Support

For issues or questions, please refer to the submission.yml for automated testing procedures or contact the development team.

---

**Last Updated**: January 15, 2024
**Version**: 1.0.0
