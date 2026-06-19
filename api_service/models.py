"""
Database models for the metadata catalog API.
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid

db = SQLAlchemy()


class Dataset(db.Model):
    __tablename__ = 'datasets'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(255), nullable=False)
    uri = db.Column(db.Text, nullable=False, unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_modified_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    columns = db.relationship('Column', backref='dataset', lazy=True, cascade='all, delete-orphan')
    tags = db.relationship('DatasetTag', backref='dataset', lazy=True, cascade='all, delete-orphan')
    dq_checks = db.relationship('DataQualityCheck', backref='dataset', lazy=True, cascade='all, delete-orphan')
    dq_results = db.relationship('DataQualityResult', backref='dataset', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self, include_schema=False):
        data = {
            'id': self.id,
            'name': self.name,
            'uri': self.uri,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_modified_at': self.last_modified_at.isoformat() if self.last_modified_at else None,
            'tags': [tag.tag for tag in self.tags]
        }
        if include_schema:
            data['schema'] = [col.to_dict() for col in self.columns]
        return data


class Column(db.Model):
    __tablename__ = 'columns'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    column_name = db.Column(db.String(255), nullable=False)
    data_type = db.Column(db.String(100), nullable=False)
    is_nullable = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    statistics = db.relationship('ColumnStatistic', backref='column', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'column_name': self.column_name,
            'data_type': self.data_type,
            'is_nullable': self.is_nullable
        }


class ColumnStatistic(db.Model):
    __tablename__ = 'column_statistics'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    column_id = db.Column(db.String(36), db.ForeignKey('columns.id'), nullable=False)
    run_id = db.Column(db.String(36), db.ForeignKey('runs.id'), nullable=False)
    null_fraction = db.Column(db.Numeric(5, 4))
    distinct_count = db.Column(db.Integer)
    min_value = db.Column(db.Text)
    max_value = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'column_id': self.column_id,
            'run_id': self.run_id,
            'null_fraction': float(self.null_fraction) if self.null_fraction else None,
            'distinct_count': self.distinct_count,
            'min_value': self.min_value,
            'max_value': self.max_value
        }


class Job(db.Model):
    __tablename__ = 'jobs'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_name = db.Column(db.String(255), nullable=False, unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    runs = db.relationship('Run', backref='job', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'job_name': self.job_name,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Run(db.Model):
    __tablename__ = 'runs'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = db.Column(db.String(36), db.ForeignKey('jobs.id'), nullable=False)
    job_name = db.Column(db.String(255), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(50), default='START')  # 'START', 'COMPLETE', 'FAIL'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    statistics = db.relationship('ColumnStatistic', backref='run', lazy=True, cascade='all, delete-orphan')
    dq_results = db.relationship('DataQualityResult', backref='run', lazy=True, cascade='all, delete-orphan')
    lineage_edges = db.relationship('LineageEdge', backref='run', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'job_id': self.job_id,
            'job_name': self.job_name,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class DataQualityCheck(db.Model):
    __tablename__ = 'data_quality_checks'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    check_type = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    results = db.relationship('DataQualityResult', backref='check', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'rule_name': self.rule_name,
            'description': self.description,
            'dataset_id': self.dataset_id,
            'check_type': self.check_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class DataQualityResult(db.Model):
    __tablename__ = 'data_quality_results'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    check_id = db.Column(db.String(36), db.ForeignKey('data_quality_checks.id'), nullable=False)
    run_id = db.Column(db.String(36), db.ForeignKey('runs.id'), nullable=False)
    dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    success = db.Column(db.Boolean, nullable=False)
    observed_value = db.Column(db.Text)
    expected_value = db.Column(db.Text)
    success_percentage = db.Column(db.Numeric(5, 2))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'check_id': self.check_id,
            'run_id': self.run_id,
            'dataset_id': self.dataset_id,
            'success': self.success,
            'observed_value': self.observed_value,
            'expected_value': self.expected_value,
            'success_percentage': float(self.success_percentage) if self.success_percentage else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class LineageEdge(db.Model):
    __tablename__ = 'lineage_edges'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    target_dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    job_id = db.Column(db.String(36), db.ForeignKey('jobs.id'))
    run_id = db.Column(db.String(36), db.ForeignKey('runs.id'), nullable=False)
    edge_type = db.Column(db.String(50), default='INPUT_TO_OUTPUT')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships to datasets
    source_dataset = db.relationship('Dataset', foreign_keys=[source_dataset_id])
    target_dataset = db.relationship('Dataset', foreign_keys=[target_dataset_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'source_dataset_id': self.source_dataset_id,
            'target_dataset_id': self.target_dataset_id,
            'job_id': self.job_id,
            'run_id': self.run_id,
            'edge_type': self.edge_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class DatasetTag(db.Model):
    __tablename__ = 'dataset_tags'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(db.String(36), db.ForeignKey('datasets.id'), nullable=False)
    tag = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'dataset_id': self.dataset_id,
            'tag': self.tag
        }
