-- Create PGCRYPTO extension for UUID support
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Datasets table - stores information about each dataset
CREATE TABLE IF NOT EXISTS datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    uri TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Columns table - stores schema information for each dataset
CREATE TABLE IF NOT EXISTS columns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    column_name VARCHAR(255) NOT NULL,
    data_type VARCHAR(100) NOT NULL,
    is_nullable BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(dataset_id, column_name)
);

-- Jobs table - stores information about data processing jobs
CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Runs table - records each execution of a job
CREATE TABLE IF NOT EXISTS runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    job_name VARCHAR(255) NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    status VARCHAR(50) NOT NULL DEFAULT 'START', -- 'START', 'COMPLETE', 'FAIL'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Column statistics table - stores computed statistics for columns
CREATE TABLE IF NOT EXISTS column_statistics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    column_id UUID NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    run_id UUID NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    null_fraction NUMERIC(5, 4),
    distinct_count INTEGER,
    min_value TEXT,
    max_value TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data quality checks table - defines the data quality rules
CREATE TABLE IF NOT EXISTS data_quality_checks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_name VARCHAR(255) NOT NULL,
    description TEXT,
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    check_type VARCHAR(100) NOT NULL, -- e.g., 'NOT_NULL', 'UNIQUE', 'IN_SET', 'RANGE', 'PATTERN'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data quality results table - stores the outcome of each data quality check for a specific run
CREATE TABLE IF NOT EXISTS data_quality_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    check_id UUID NOT NULL REFERENCES data_quality_checks(id) ON DELETE CASCADE,
    run_id UUID NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    success BOOLEAN NOT NULL,
    observed_value TEXT,
    expected_value TEXT,
    success_percentage NUMERIC(5, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Lineage edges table - represents the lineage graph (DAG)
CREATE TABLE IF NOT EXISTS lineage_edges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    target_dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    job_id UUID REFERENCES jobs(id) ON DELETE CASCADE,
    run_id UUID NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    edge_type VARCHAR(50) DEFAULT 'INPUT_TO_OUTPUT', -- e.g., 'INPUT_TO_OUTPUT', 'DEPENDENCY'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Dataset tags table - for flexible tagging/categorization
CREATE TABLE IF NOT EXISTS dataset_tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    tag VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(dataset_id, tag)
);

-- Create indexes for performance optimization
CREATE INDEX IF NOT EXISTS idx_columns_dataset_id ON columns(dataset_id);
CREATE INDEX IF NOT EXISTS idx_column_statistics_column_id ON column_statistics(column_id);
CREATE INDEX IF NOT EXISTS idx_column_statistics_run_id ON column_statistics(run_id);
CREATE INDEX IF NOT EXISTS idx_runs_job_id ON runs(job_id);
CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status);
CREATE INDEX IF NOT EXISTS idx_data_quality_checks_dataset_id ON data_quality_checks(dataset_id);
CREATE INDEX IF NOT EXISTS idx_data_quality_results_check_id ON data_quality_results(check_id);
CREATE INDEX IF NOT EXISTS idx_data_quality_results_run_id ON data_quality_results(run_id);
CREATE INDEX IF NOT EXISTS idx_data_quality_results_dataset_id ON data_quality_results(dataset_id);
CREATE INDEX IF NOT EXISTS idx_lineage_edges_source ON lineage_edges(source_dataset_id);
CREATE INDEX IF NOT EXISTS idx_lineage_edges_target ON lineage_edges(target_dataset_id);
CREATE INDEX IF NOT EXISTS idx_lineage_edges_run_id ON lineage_edges(run_id);
CREATE INDEX IF NOT EXISTS idx_dataset_tags_dataset_id ON dataset_tags(dataset_id);
CREATE INDEX IF NOT EXISTS idx_dataset_tags_tag ON dataset_tags(tag);
CREATE INDEX IF NOT EXISTS idx_datasets_name ON datasets(name);
CREATE INDEX IF NOT EXISTS idx_datasets_uri ON datasets(uri);
