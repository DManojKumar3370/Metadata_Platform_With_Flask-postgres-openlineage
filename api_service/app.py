"""
Flask REST API for the metadata catalog.
"""
import os
from flask import Flask, request, jsonify
from datetime import datetime
from sqlalchemy import or_, and_
import logging
from models import (
    db, Dataset, Column, Job, Run, DataQualityCheck, DataQualityResult, 
    LineageEdge, ColumnStatistic, DatasetTag
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Database configuration
database_url = os.environ.get('DATABASE_URL', 'postgresql://user:password@db:5432/metadata_db')
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JSON_SORT_KEYS'] = False

db.init_app(app)

# ==================== Helper Functions ====================

def get_dataset_full_metadata(dataset_id):
    """Get complete metadata profile for a dataset."""
    dataset = Dataset.query.get(dataset_id)
    if not dataset:
        return None
    
    data = dataset.to_dict(include_schema=True)
    
    # Get latest run statistics
    latest_stats = db.session.query(ColumnStatistic).join(
        Run, ColumnStatistic.run_id == Run.id
    ).filter(
        Column.dataset_id == dataset_id
    ).order_by(Run.created_at.desc()).limit(1).all()
    
    if latest_stats:
        data['latest_statistics'] = [stat.to_dict() for stat in latest_stats]
    
    # Get latest data quality results
    dq_results = DataQualityResult.query.filter_by(
        dataset_id=dataset_id
    ).order_by(DataQualityResult.created_at.desc()).limit(10).all()
    
    data['data_quality_results'] = [result.to_dict() for result in dq_results]
    
    # Get recent runs
    recent_runs = Run.query.join(
        DataQualityResult, Run.id == DataQualityResult.run_id, isouter=True
    ).filter(
        DataQualityResult.dataset_id == dataset_id
    ).order_by(Run.created_at.desc()).distinct(Run.id).limit(5).all()
    
    data['recent_runs'] = [run.to_dict() for run in recent_runs]
    
    return data


def build_lineage_graph(dataset_id, direction='both'):
    """Build lineage graph for a dataset (upstream, downstream, or both)."""
    graph = {
        'source_dataset_id': dataset_id,
        'upstream': [],
        'downstream': []
    }
    
    # Upstream lineage (inputs to this dataset)
    if direction in ['upstream', 'both']:
        upstream_edges = LineageEdge.query.filter_by(
            target_dataset_id=dataset_id
        ).all()
        
        for edge in upstream_edges:
            graph['upstream'].append({
                'edge': edge.to_dict(),
                'dataset': edge.source_dataset.to_dict() if edge.source_dataset else None,
                'job_id': edge.job_id,
                'run_id': edge.run_id
            })
    
    # Downstream lineage (outputs from this dataset)
    if direction in ['downstream', 'both']:
        downstream_edges = LineageEdge.query.filter_by(
            source_dataset_id=dataset_id
        ).all()
        
        for edge in downstream_edges:
            graph['downstream'].append({
                'edge': edge.to_dict(),
                'dataset': edge.target_dataset.to_dict() if edge.target_dataset else None,
                'job_id': edge.job_id,
                'run_id': edge.run_id
            })
    
    return graph


# ==================== Endpoints ====================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    try:
        db.session.execute('SELECT 1')
        return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()}), 200
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500


@app.route('/datasets', methods=['POST'])
def create_dataset():
    """Register a new dataset and its schema."""
    try:
        data = request.get_json()
        
        # Validation
        if not data or 'name' not in data or 'uri' not in data:
            return jsonify({'error': 'Missing required fields: name, uri'}), 400
        
        # Check if dataset with same URI already exists
        existing = Dataset.query.filter_by(uri=data['uri']).first()
        if existing:
            return jsonify({'error': f"Dataset with URI '{data['uri']}' already exists"}), 409
        
        # Create dataset
        dataset = Dataset(
            name=data['name'],
            uri=data['uri'],
            description=data.get('description', '')
        )
        
        db.session.add(dataset)
        db.session.flush()  # Get the ID without committing
        
        # Add columns if provided
        if 'schema' in data and isinstance(data['schema'], list):
            for col_info in data['schema']:
                if 'name' not in col_info or 'type' not in col_info:
                    db.session.rollback()
                    return jsonify({'error': 'Schema columns must have name and type'}), 400
                
                column = Column(
                    dataset_id=dataset.id,
                    column_name=col_info['name'],
                    data_type=col_info['type'],
                    is_nullable=col_info.get('is_nullable', True)
                )
                db.session.add(column)
        
        # Add tags if provided
        if 'tags' in data and isinstance(data['tags'], list):
            for tag in data['tags']:
                tag_obj = DatasetTag(dataset_id=dataset.id, tag=tag)
                db.session.add(tag_obj)
        
        db.session.commit()
        
        return jsonify({
            'id': dataset.id,
            'message': 'Dataset created successfully',
            'dataset': dataset.to_dict(include_schema=True)
        }), 201
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating dataset: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/datasets/<dataset_id>', methods=['GET'])
def get_dataset(dataset_id):
    """Retrieve a dataset's full metadata profile."""
    try:
        metadata = get_dataset_full_metadata(dataset_id)
        if not metadata:
            return jsonify({'error': 'Dataset not found'}), 404
        
        return jsonify(metadata), 200
    except Exception as e:
        logger.error(f"Error retrieving dataset: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/datasets/<dataset_id>/lineage', methods=['GET'])
def get_dataset_lineage(dataset_id):
    """Get upstream and downstream lineage for a dataset."""
    try:
        dataset = Dataset.query.get(dataset_id)
        if not dataset:
            return jsonify({'error': 'Dataset not found'}), 404
        
        direction = request.args.get('direction', 'both')
        lineage = build_lineage_graph(dataset_id, direction)
        
        return jsonify(lineage), 200
    except Exception as e:
        logger.error(f"Error retrieving lineage: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/search', methods=['GET'])
def search_datasets():
    """Search datasets by name or tag."""
    try:
        query = request.args.get('q', '').strip()
        tag = request.args.get('tag', '').strip()
        
        if not query and not tag:
            return jsonify({'error': 'Provide either q (query) or tag parameter'}), 400
        
        filters = []
        
        if query:
            filters.append(
                or_(
                    Dataset.name.ilike(f'%{query}%'),
                    Dataset.description.ilike(f'%{query}%')
                )
            )
        
        if tag:
            # Search by tag
            tagged_datasets = db.session.query(Dataset).join(
                DatasetTag, Dataset.id == DatasetTag.dataset_id
            ).filter(DatasetTag.tag.ilike(f'%{tag}%')).all()
            
            if query:
                results = Dataset.query.filter(*filters).all()
                # Combine results
                results = list(set(results + tagged_datasets))
            else:
                results = tagged_datasets
        else:
            results = Dataset.query.filter(*filters).all()
        
        return jsonify({
            'count': len(results),
            'results': [dataset.to_dict(include_schema=False) for dataset in results]
        }), 200
    except Exception as e:
        logger.error(f"Error searching datasets: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/jobs', methods=['POST'])
def create_job():
    """Create a new job."""
    try:
        data = request.get_json()
        
        if not data or 'job_name' not in data:
            return jsonify({'error': 'Missing required field: job_name'}), 400
        
        existing = Job.query.filter_by(job_name=data['job_name']).first()
        if existing:
            return jsonify({'error': f"Job '{data['job_name']}' already exists"}), 409
        
        job = Job(
            job_name=data['job_name'],
            description=data.get('description', '')
        )
        
        db.session.add(job)
        db.session.commit()
        
        return jsonify({
            'id': job.id,
            'message': 'Job created successfully',
            'job': job.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating job: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/runs', methods=['POST'])
def create_run():
    """Create a new run for a job."""
    try:
        data = request.get_json()
        
        if not data or 'job_id' not in data or 'job_name' not in data:
            return jsonify({'error': 'Missing required fields: job_id, job_name'}), 400
        
        run = Run(
            job_id=data['job_id'],
            job_name=data['job_name'],
            start_time=datetime.fromisoformat(data['start_time']) if 'start_time' in data else datetime.utcnow(),
            status=data.get('status', 'START')
        )
        
        db.session.add(run)
        db.session.commit()
        
        return jsonify({
            'id': run.id,
            'message': 'Run created successfully',
            'run': run.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating run: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/runs/<run_id>', methods=['PUT'])
def update_run(run_id):
    """Update a run (e.g., mark as complete)."""
    try:
        run = Run.query.get(run_id)
        if not run:
            return jsonify({'error': 'Run not found'}), 404
        
        data = request.get_json()
        
        if 'status' in data:
            run.status = data['status']
        
        if 'end_time' in data:
            run.end_time = datetime.fromisoformat(data['end_time'])
        else:
            run.end_time = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Run updated successfully',
            'run': run.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating run: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/runs/<run_id>/statistics', methods=['POST'])
def add_run_statistics(run_id):
    """Add column statistics for a run."""
    try:
        run = Run.query.get(run_id)
        if not run:
            return jsonify({'error': 'Run not found'}), 404
        
        data = request.get_json()
        
        if not isinstance(data, list):
            data = [data]
        
        for stat_data in data:
            column_id = stat_data.get('column_id')
            if not column_id:
                return jsonify({'error': 'Missing column_id'}), 400
            
            column = Column.query.get(column_id)
            if not column:
                return jsonify({'error': f'Column {column_id} not found'}), 404
            
            stat = ColumnStatistic(
                column_id=column_id,
                run_id=run_id,
                null_fraction=stat_data.get('null_fraction'),
                distinct_count=stat_data.get('distinct_count'),
                min_value=stat_data.get('min_value'),
                max_value=stat_data.get('max_value')
            )
            db.session.add(stat)
        
        db.session.commit()
        
        return jsonify({'message': 'Statistics added successfully'}), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding statistics: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/runs/<run_id>/dq_results', methods=['POST'])
def add_dq_results(run_id):
    """Add data quality results for a run."""
    try:
        run = Run.query.get(run_id)
        if not run:
            return jsonify({'error': 'Run not found'}), 404
        
        data = request.get_json()
        
        if not isinstance(data, list):
            data = [data]
        
        for result_data in data:
            # Get or create DQ check
            check_id = result_data.get('check_id')
            if not check_id:
                # Create new check if not provided
                check = DataQualityCheck(
                    rule_name=result_data.get('rule_name', 'Unknown'),
                    description=result_data.get('description', ''),
                    dataset_id=result_data.get('dataset_id'),
                    check_type=result_data.get('check_type', 'UNKNOWN')
                )
                db.session.add(check)
                db.session.flush()
                check_id = check.id
            
            result = DataQualityResult(
                check_id=check_id,
                run_id=run_id,
                dataset_id=result_data.get('dataset_id'),
                success=result_data.get('success', False),
                observed_value=result_data.get('observed_value'),
                expected_value=result_data.get('expected_value'),
                success_percentage=result_data.get('success_percentage')
            )
            db.session.add(result)
        
        db.session.commit()
        
        return jsonify({'message': 'Data quality results added successfully'}), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding DQ results: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/openlineage/events', methods=['POST'])
def receive_openlineage_event():
    """Consume OpenLineage events and populate lineage in the database."""
    try:
        event = request.get_json()
        
        if not event:
            return jsonify({'error': 'Empty event body'}), 400
        
        event_type = event.get('eventType')
        run_info = event.get('run', {})
        job_info = event.get('job', {})
        inputs = event.get('inputs', [])
        outputs = event.get('outputs', [])
        
        run_id = run_info.get('runId', '').split('/')[-1]  # Extract UUID from namespaced ID
        job_name = job_info.get('name', 'unknown_job')
        
        # Find or create job
        job = Job.query.filter_by(job_name=job_name).first()
        if not job:
            job = Job(job_name=job_name, description=f"Job from OpenLineage event: {job_name}")
            db.session.add(job)
            db.session.flush()
        
        # Find or create run
        run = Run.query.get(run_id)
        if not run:
            run = Run(
                id=run_id,
                job_id=job.id,
                job_name=job_name,
                start_time=datetime.fromisoformat(event.get('eventTime', datetime.utcnow().isoformat()).replace('Z', '+00:00')),
                status=event_type if event_type else 'START'
            )
            db.session.add(run)
            db.session.flush()
        else:
            run.status = event_type if event_type else run.status
            if event_type == 'COMPLETE':
                run.end_time = datetime.fromisoformat(event.get('eventTime', datetime.utcnow().isoformat()).replace('Z', '+00:00'))
            elif event_type == 'FAIL':
                run.end_time = datetime.fromisoformat(event.get('eventTime', datetime.utcnow().isoformat()).replace('Z', '+00:00'))
        
        # Process input and output datasets
        input_ids = []
        output_ids = []
        
        for input_ds in inputs:
            dataset_uri = input_ds.get('name', '')
            # Find or create input dataset
            ds = Dataset.query.filter_by(uri=dataset_uri).first()
            if not ds:
                ds = Dataset(
                    name=dataset_uri.split('/')[-1],
                    uri=dataset_uri,
                    description=f"Dataset from OpenLineage event"
                )
                db.session.add(ds)
                db.session.flush()
            input_ids.append(ds.id)
        
        for output_ds in outputs:
            dataset_uri = output_ds.get('name', '')
            # Find or create output dataset
            ds = Dataset.query.filter_by(uri=dataset_uri).first()
            if not ds:
                ds = Dataset(
                    name=dataset_uri.split('/')[-1],
                    uri=dataset_uri,
                    description=f"Dataset from OpenLineage event"
                )
                db.session.add(ds)
                db.session.flush()
            output_ids.append(ds.id)
        
        # Create lineage edges
        for input_id in input_ids:
            for output_id in output_ids:
                # Check if edge already exists
                existing_edge = LineageEdge.query.filter_by(
                    source_dataset_id=input_id,
                    target_dataset_id=output_id,
                    run_id=run_id
                ).first()
                
                if not existing_edge:
                    edge = LineageEdge(
                        source_dataset_id=input_id,
                        target_dataset_id=output_id,
                        job_id=job.id,
                        run_id=run_id,
                        edge_type='INPUT_TO_OUTPUT'
                    )
                    db.session.add(edge)
        
        db.session.commit()
        
        return jsonify({
            'message': 'OpenLineage event processed successfully',
            'event_type': event_type,
            'run_id': run_id,
            'job_name': job_name
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error processing OpenLineage event: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/lineage/edges', methods=['GET'])
def get_lineage_edges():
    """Get all lineage edges."""
    try:
        edges = LineageEdge.query.all()
        return jsonify({
            'count': len(edges),
            'edges': [edge.to_dict() for edge in edges]
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving lineage edges: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=False)
