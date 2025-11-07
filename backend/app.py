from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import uuid
from pathlib import Path
from processor import ReportProcessor
import traceback

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = Path('uploads')
OUTPUT_FOLDER = Path('outputs')
ALLOWED_EXTENSIONS = {'xlsx', 'csv', 'xls'}

UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size

# Store processing jobs in memory (use Redis/DB for production)
jobs = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Report Processing API is running'})


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """Upload Journey and RDS files"""
    try:
        # Validate files
        if 'journey_file' not in request.files or 'rds_file' not in request.files:
            return jsonify({'error': 'Both Journey and RDS files are required'}), 400
        
        journey_file = request.files['journey_file']
        rds_file = request.files['rds_file']
        
        if journey_file.filename == '' or rds_file.filename == '':
            return jsonify({'error': 'No files selected'}), 400
        
        if not allowed_file(journey_file.filename) or not allowed_file(rds_file.filename):
            return jsonify({'error': 'Invalid file type. Only .xlsx, .xls, and .csv files are allowed'}), 400
        
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        job_folder = UPLOAD_FOLDER / job_id
        job_folder.mkdir(exist_ok=True)
        
        # Save files
        journey_filename = secure_filename(journey_file.filename)
        rds_filename = secure_filename(rds_file.filename)
        
        journey_path = job_folder / journey_filename
        rds_path = job_folder / rds_filename
        
        journey_file.save(str(journey_path))
        rds_file.save(str(rds_path))
        
        # Store job info
        jobs[job_id] = {
            'status': 'uploaded',
            'journey_file': str(journey_path),
            'rds_file': str(rds_path),
            'output_folder': str(OUTPUT_FOLDER / job_id)
        }
        
        return jsonify({
            'job_id': job_id,
            'message': 'Files uploaded successfully',
            'files': {
                'journey': journey_filename,
                'rds': rds_filename
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/api/process/<job_id>', methods=['POST'])
def process_files(job_id):
    """Process uploaded files"""
    try:
        if job_id not in jobs:
            return jsonify({'error': 'Job not found'}), 404
        
        job = jobs[job_id]
        
        if job['status'] == 'processing':
            return jsonify({'error': 'Job is already being processed'}), 400
        
        # Update status
        jobs[job_id]['status'] = 'processing'
        
        # Get configuration from request
        config = request.json or {}
        exclude_keywords = config.get('exclude_keywords', ["RMM", "MAC", "CDS", "MAG", "Zinio"])
        header_row = config.get('header_row', 6)  # 0-indexed
        
        # Create output folder
        output_folder = Path(job['output_folder'])
        output_folder.mkdir(exist_ok=True)
        
        # Process files
        processor = ReportProcessor(
            journey_file=job['journey_file'],
            rds_file=job['rds_file'],
            output_folder=str(output_folder),
            exclude_keywords=exclude_keywords,
            header_row=header_row
        )
        
        results = processor.process_all()
        
        # Update job with results
        jobs[job_id]['status'] = 'completed'
        jobs[job_id]['results'] = results
        jobs[job_id]['output_files'] = {
            'cleaned': str(output_folder / 'journey_cleaned.xlsx'),
            'journey_pivot': str(output_folder / 'journey_pivot.xlsx'),
            'rds_pivot': str(output_folder / 'rds_pivot.xlsx'),
            'final': str(output_folder / 'final_merged.csv'),
            'final_excel': str(output_folder / 'final_merged.xlsx')
        }
        
        return jsonify({
            'job_id': job_id,
            'status': 'completed',
            'results': results
        }), 200
        
    except Exception as e:
        jobs[job_id]['status'] = 'failed'
        jobs[job_id]['error'] = str(e)
        jobs[job_id]['traceback'] = traceback.format_exc()
        
        return jsonify({
            'error': f'Processing failed: {str(e)}',
            'details': traceback.format_exc()
        }), 500


@app.route('/api/status/<job_id>', methods=['GET'])
def get_status(job_id):
    """Get job status"""
    if job_id not in jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = jobs[job_id]
    response = {
        'job_id': job_id,
        'status': job['status']
    }
    
    if 'results' in job:
        response['results'] = job['results']
    
    if 'error' in job:
        response['error'] = job['error']
    
    return jsonify(response), 200


@app.route('/api/download/<job_id>/<file_type>', methods=['GET'])
def download_file(job_id, file_type):
    """Download processed files"""
    try:
        if job_id not in jobs:
            return jsonify({'error': 'Job not found'}), 404
        
        job = jobs[job_id]
        
        if job['status'] != 'completed':
            return jsonify({'error': 'Job not completed yet'}), 400
        
        if 'output_files' not in job:
            return jsonify({'error': 'No output files available'}), 404
        
        file_map = {
            'cleaned': job['output_files']['cleaned'],
            'journey_pivot': job['output_files']['journey_pivot'],
            'rds_pivot': job['output_files']['rds_pivot'],
            'final': job['output_files']['final'],
            'final_excel': job['output_files']['final_excel']
        }
        
        if file_type not in file_map:
            return jsonify({'error': 'Invalid file type'}), 400
        
        file_path = file_map[file_type]
        
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path)
        )
        
    except Exception as e:
        return jsonify({'error': f'Download failed: {str(e)}'}), 500


@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    """List all jobs"""
    job_list = []
    for job_id, job in jobs.items():
        job_list.append({
            'job_id': job_id,
            'status': job['status'],
            'has_results': 'results' in job
        })
    return jsonify({'jobs': job_list}), 200


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

