from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import uuid
from werkzeug.utils import secure_filename
import json
import base64
import cv2
from frame import extract_frames
from utils import PatchProcessor
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frontend')
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')

# ===== FIXED CORS CONFIGURATION =====
# Allow all origins for development (since frontend will be served from Flask)
CORS(app, origins="*", supports_credentials=True)

# ===== CONFIGURATION =====
UPLOAD_FOLDER = 'uploads'
RESULTS_FOLDER = 'results'
DATASET_FOLDER = 'dataset/tests'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)
os.makedirs(DATASET_FOLDER, exist_ok=True)

processor = PatchProcessor()

# ===== FRONTEND ROUTES =====
@app.route('/')
def serve_frontend():
    """Serve the main dashboard page"""
    try:
        return send_from_directory(app.static_folder, 'index.html')
    except:
        return jsonify({"error": "Frontend files not found. Make sure frontend folder exists."}), 404

@app.route('/<path:path>')
def serve_static(path):
    """Serve static files (CSS, JS, images)"""
    try:
        return send_from_directory(app.static_folder, path)
    except:
        return jsonify({"error": f"File not found: {path}"}), 404

# ===== API ROUTES =====

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "paddy-offtype-detector",
        "version": "1.0.0"
    }), 200

@app.route('/api/upload', methods=['POST'])
def upload_video():
    """Handle video upload"""
    print("=== UPLOAD VIDEO ENDPOINT CALLED ===")
    
    if 'video' not in request.files:
        print("No video file in request")
        return jsonify({'error': 'No video file provided'}), 400
    
    file = request.files['video']
    if file.filename == '':
        print("Empty filename")
        return jsonify({'error': 'No file selected'}), 400
    
    print(f"File received: {file.filename}")
    
    if file and allowed_file(file.filename):
        # Generate unique filename
        filename = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())[:8]
        filename = f"{unique_id}_{filename}"
        
        # Save video
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        print(f"Saving to: {video_path}")
        file.save(video_path)
        
        # Verify file was saved
        if os.path.exists(video_path):
            file_size = os.path.getsize(video_path)
            print(f"File saved successfully. Size: {file_size} bytes")
        else:
            print("ERROR: File was not saved!")
        
        return jsonify({
            'message': 'Video uploaded successfully',
            'filename': filename,
            'video_path': video_path
        }), 200
    
    print(f"Invalid file type: {file.filename}")
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/extract-frames', methods=['POST'])
def extract_frames_endpoint():
    """Extract frames from video at 1 FPS"""
    print("=== EXTRACT FRAMES ENDPOINT CALLED ===")
    
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON'}), 400
    
    data = request.get_json()
    print(f"Request data: {data}")
    video_filename = data.get('filename')
    
    if not video_filename:
        return jsonify({'error': 'No filename provided'}), 400
    
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], video_filename)
    print(f"Looking for video at: {video_path}")
    
    if not os.path.exists(video_path):
        print(f"Video file not found: {video_path}")
        return jsonify({'error': 'Video file not found'}), 404
    
    try:
        print(f"Starting frame extraction from: {video_path}")
        # Extract frames using the exact logic from workflow
        num_frames = extract_frames(video_path, DATASET_FOLDER)
        print(f"Extracted {num_frames} frames")
        
        # Get list of extracted frames
        frames = sorted([f for f in os.listdir(DATASET_FOLDER) if f.endswith('.jpg')])
        print(f"Found {len(frames)} frames in dataset folder")
        
        return jsonify({
            'message': f'Successfully extracted {num_frames} frames',
            'num_frames': num_frames,
            'frames': frames[:10]  # Return first 10 frames
        }), 200
        
    except Exception as e:
        print(f"Error during frame extraction: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/process', methods=['POST'])
def process_images():
    """Process extracted images with selected model"""
    print("=== PROCESS IMAGES ENDPOINT CALLED ===")
    
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON'}), 400
    
    data = request.get_json()
    print(f"Process request data: {data}")
    model_type = data.get('model_type', 'random_forest')
    frame_index = data.get('frame_index', 0)
    
    print(f"Model type: {model_type}, Frame index: {frame_index}")
    
    # Find the frame file
    frames = sorted([f for f in os.listdir(DATASET_FOLDER) if f.endswith('.jpg')])
    print(f"Available frames: {frames}")
    
    if not frames:
        print("No frames found in dataset folder")
        return jsonify({'error': 'No frames found. Please extract frames first.'}), 404
    
    if frame_index >= len(frames):
        frame_index = 0
        print(f"Frame index adjusted to: {frame_index}")
    
    frame_path = os.path.join(DATASET_FOLDER, frames[frame_index])
    print(f"Processing frame: {frame_path}")
    
    try:
        # Process with selected model
        if model_type == 'random_forest':
            print("Using Random Forest model")
            result = processor.process_image_rf(frame_path)
        elif model_type == 'cnn':
            print("Using CNN model")
            result = processor.process_image_cnn(frame_path)
        else:
            print(f"Invalid model type: {model_type}")
            return jsonify({'error': 'Invalid model type'}), 400
        
        # Save results
        result_id = str(uuid.uuid4())[:8]
        result_dir = os.path.join(RESULTS_FOLDER, result_id)
        print(f"Saving results to: {result_dir}")
        processor.save_results(result, result_dir)
        
        # Convert images to base64 for frontend display
        def image_to_base64(img_array):
            _, buffer = cv2.imencode('.jpg', cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR))
            return base64.b64encode(buffer).decode('utf-8')
        
        response_data = {
            'result_id': result_id,
            'frame_name': frames[frame_index],
            'metrics': result['metrics'],
            'grid_map': result['grid_map'],
            'images': {
                'original': image_to_base64(result['original']),
                'highlighted': image_to_base64(result['highlighted'])
            }
        }
        
        print(f"Processing complete. Result ID: {result_id}")
        return jsonify(response_data), 200
        
    except Exception as e:
        print(f"Error during processing: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/results/<result_id>/<filename>')
def get_result_file(result_id, filename):
    """Serve result files"""
    result_dir = os.path.join(RESULTS_FOLDER, result_id)
    if os.path.exists(result_dir):
        return send_from_directory(result_dir, filename)
    return jsonify({'error': 'Result not found'}), 404

@app.route('/api/frames')
def list_frames():
    """List all extracted frames"""
    frames = sorted([f for f in os.listdir(DATASET_FOLDER) if f.endswith('.jpg')])
    return jsonify({'frames': frames}), 200

@app.route('/api/clear', methods=['POST'])
def clear_data():
    """Clear all extracted data"""
    import shutil
    try:
        # Clear dataset folder
        if os.path.exists(DATASET_FOLDER):
            shutil.rmtree(DATASET_FOLDER)
            os.makedirs(DATASET_FOLDER)
        
        # Clear results folder
        if os.path.exists(RESULTS_FOLDER):
            shutil.rmtree(RESULTS_FOLDER)
            os.makedirs(RESULTS_FOLDER)
        
        # Clear uploads folder
        if os.path.exists(UPLOAD_FOLDER):
            for file in os.listdir(UPLOAD_FOLDER):
                file_path = os.path.join(UPLOAD_FOLDER, file)
                try:
                    if os.path.isfile(file_path):
                        os.unlink(file_path)
                except Exception as e:
                    print(f"Error deleting {file_path}: {e}")
        
        return jsonify({'message': 'All data cleared successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/status')
def system_status():
    """Get system status"""
    status = {
        'uploads': {
            'folder': UPLOAD_FOLDER,
            'exists': os.path.exists(UPLOAD_FOLDER),
            'files': os.listdir(UPLOAD_FOLDER) if os.path.exists(UPLOAD_FOLDER) else []
        },
        'dataset': {
            'folder': DATASET_FOLDER,
            'exists': os.path.exists(DATASET_FOLDER),
            'files': os.listdir(DATASET_FOLDER) if os.path.exists(DATASET_FOLDER) else []
        },
        'results': {
            'folder': RESULTS_FOLDER,
            'exists': os.path.exists(RESULTS_FOLDER)
        }
    }
    return jsonify(status), 200

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
if __name__ == '__main__':
    print("="*60)
    print("PADDY OFF-TYPE DETECTION SYSTEM")
    print("="*60)
    print(f"Current directory: {os.getcwd()}")
    print(f"Frontend directory: {FRONTEND_DIR}")
    print(f"Frontend exists: {os.path.exists(FRONTEND_DIR)}")
    
    if os.path.exists(FRONTEND_DIR):
        print(f"Files in frontend: {os.listdir(FRONTEND_DIR)}")
    else:
        print("ERROR: Frontend folder not found!")
    
    print(f"Upload folder: {UPLOAD_FOLDER} (exists: {os.path.exists(UPLOAD_FOLDER)})")
    print(f"Dataset folder: {DATASET_FOLDER} (exists: {os.path.exists(DATASET_FOLDER)})")
    print("="*60)
    print("Starting Flask server...")
    print("Access the dashboard at: http://localhost:5000")
    print("="*60)
    
    app.run(debug=True, port=5000)