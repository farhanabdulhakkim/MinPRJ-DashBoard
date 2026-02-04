// Configuration
const API_BASE_URL = '/api';
let currentVideoFile = null;
let selectedModel = 'random_forest';
let currentResultId = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const videoFileInput = document.getElementById('videoFile');
const uploadStatus = document.getElementById('uploadStatus');
const videoInfo = document.getElementById('videoInfo');
const fileName = document.getElementById('fileName');
const extractionStatus = document.getElementById('extractionStatus');
const framesInfo = document.getElementById('framesInfo');
const framesCount = document.getElementById('framesCount');
const loading = document.getElementById('loading');
const results = document.getElementById('results');
const noResults = document.getElementById('noResults');
const originalImage = document.getElementById('originalImage');
const highlightedImage = document.getElementById('highlightedImage');
const metricsGrid = document.getElementById('metricsGrid');
const gridMap = document.getElementById('gridMap');
const performanceMetrics = document.getElementById('performanceMetrics');

// Global prevention of unwanted refreshes
document.addEventListener('submit', (e) => {
    e.preventDefault();
    return false;
});

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    console.log('Dashboard initialized');
    
    // File upload handling - FIXED with event passing
    videoFileInput.addEventListener('change', (e) => {
        console.log('File selected via input');
        e.preventDefault();
        handleFileUpload(e);
    });
    
    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = '#764ba2';
    });
    
    uploadArea.addEventListener('dragleave', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = '#667eea';
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = '#667eea';
        
        if (e.dataTransfer.files.length) {
            console.log('File dropped:', e.dataTransfer.files[0].name);
            videoFileInput.files = e.dataTransfer.files;
            handleFileUpload(e);
        }
    });
    
    // Initialize model selection
    initializeModelSelection();
});

// Initialize model selection on page load
function initializeModelSelection() {
    // Auto-select Random Forest by default
    const rfCard = document.querySelector('.model-card:nth-child(1)');
    if (rfCard) {
        rfCard.classList.add('selected');
    }
    
    // Add click handlers to model cards
    document.querySelectorAll('.model-card').forEach((card, index) => {
        card.addEventListener('click', function(e) {
            e.preventDefault();
            const modelType = index === 0 ? 'random_forest' : 'cnn';
            selectModel(modelType, this);
        });
    });
}

// Handle file upload - COMPLETELY FIXED VERSION
async function handleFileUpload(event) {
    console.log('=== handleFileUpload START ===');
    
    // Prevent default behavior to stop page refresh
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    
    const file = videoFileInput.files[0];
    if (!file) {
        console.log('No file selected');
        return;
    }
    
    console.log('Processing file:', file.name, 'Size:', file.size);
    currentVideoFile = file;
    
    // Show file info
    fileName.textContent = `File: ${file.name} (${formatFileSize(file.size)})`;
    videoInfo.style.display = 'block';
    uploadStatus.innerHTML = '';
    
    // Upload to backend
    const formData = new FormData();
    formData.append('video', file);
    
    try {
        showStatus('Uploading video...', 'info');
        console.log('Sending to:', `${API_BASE_URL}/upload`);
        
        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });
        
        console.log('Response status:', response.status);
        const data = await response.json();
        console.log('Response data:', data);
        
        if (response.ok) {
            showStatus('Video uploaded successfully!', 'success');
            currentVideoFile = data.filename;
            console.log('Saved as:', currentVideoFile);
        } else {
            showStatus(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showStatus(`Upload failed: ${error.message}`, 'error');
    }
    console.log('=== handleFileUpload END ===');
}

// Extract frames from video
async function extractFrames() {
    console.log('=== extractFrames called ===');
    if (!currentVideoFile) {
        showStatus('Please upload a video first', 'error');
        return;
    }
    
    try {
        showStatus('Extracting frames at 1 FPS...', 'info');
        extractionStatus.innerHTML = '';
        
        const filename = typeof currentVideoFile === 'string' ? currentVideoFile : currentVideoFile.name;
        console.log('Extracting frames for:', filename);
        
        const response = await fetch(`${API_BASE_URL}/extract-frames`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ filename: filename })
        });
        
        console.log('Extract response status:', response.status);
        const data = await response.json();
        console.log('Extract response data:', data);
        
        if (response.ok) {
            showStatus(`Successfully extracted ${data.num_frames} frames!`, 'success');
            framesCount.textContent = `Extracted ${data.num_frames} frames from video`;
            framesInfo.style.display = 'block';
            
            // Auto-select first model card if not selected
            if (!document.querySelector('.model-card.selected')) {
                selectModel('random_forest');
            }
        } else {
            showStatus(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('Extract frames error:', error);
        showStatus(`Extraction failed: ${error.message}`, 'error');
    }
}

// Select ML model - FIXED VERSION (no event parameter needed)
function selectModel(modelType, clickedElement) {
    console.log('Selected model:', modelType);
    selectedModel = modelType;
    
    // Update UI
    document.querySelectorAll('.model-card').forEach(card => {
        card.classList.remove('selected');
    });
    
    // If clickedElement is provided, use it
    if (clickedElement) {
        clickedElement.classList.add('selected');
    } else {
        // Otherwise find the correct card
        const cards = document.querySelectorAll('.model-card');
        cards.forEach(card => {
            const title = card.querySelector('h3').textContent;
            if ((modelType === 'random_forest' && title.includes('Random Forest')) ||
                (modelType === 'cnn' && title.includes('CNN'))) {
                card.classList.add('selected');
            }
        });
    }
}

// Process selected frame with chosen model
async function processSelectedFrame() {
    console.log('=== processSelectedFrame called ===');
    if (!selectedModel) {
        showStatus('Please select a model first', 'error');
        return;
    }
    
    try {
        loading.style.display = 'block';
        results.style.display = 'none';
        noResults.style.display = 'none';
        
        console.log('Processing with model:', selectedModel);
        
        const response = await fetch(`${API_BASE_URL}/process`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                model_type: selectedModel,
                frame_index: 0
            })
        });
        
        console.log('Process response status:', response.status);
        const data = await response.json();
        console.log('Process response data:', data);
        
        if (response.ok) {
            currentResultId = data.result_id;
            console.log('Result ID:', currentResultId);
            displayResults(data);
        } else {
            showStatus(`Error: ${data.error}`, 'error');
            loading.style.display = 'none';
            noResults.style.display = 'block';
        }
    } catch (error) {
        console.error('Process error:', error);
        showStatus(`Processing failed: ${error.message}`, 'error');
        loading.style.display = 'none';
        noResults.style.display = 'block';
    }
}

// Display analysis results
function displayResults(data) {
    loading.style.display = 'none';
    results.style.display = 'block';
    noResults.style.display = 'none';
    
    // Display images
    originalImage.src = `data:image/jpeg;base64,${data.images.original}`;
    highlightedImage.src = `data:image/jpeg;base64,${data.images.highlighted}`;
    
    // Display metrics
    displayMetrics(data.metrics);
    
    // Display grid map
    displayGridMap(data.grid_map);
    
    // Display detailed metrics
    displayPerformanceMetrics(data.metrics);
}

// Display metrics in cards
function displayMetrics(metrics) {
    metricsGrid.innerHTML = '';
    
    const metricCards = [
        { label: 'Accuracy', value: metrics.accuracy, color: '#4CAF50', icon: 'fas fa-bullseye' },
        { label: 'Precision', value: metrics.precision, color: '#2196F3', icon: 'fas fa-crosshairs' },
        { label: 'Recall', value: metrics.recall, color: '#FF9800', icon: 'fas fa-search' },
        { label: 'IoU Score', value: metrics.iou, color: '#9C27B0', icon: 'fas fa-overlap' }
    ];
    
    metricCards.forEach(metric => {
        const card = document.createElement('div');
        card.className = 'metric-card';
        card.style.borderTopColor = metric.color;
        
        card.innerHTML = `
            <i class="${metric.icon}" style="color: ${metric.color}; font-size: 24px;"></i>
            <div class="metric-value">${(metric.value * 100).toFixed(2)}%</div>
            <div class="metric-label">${metric.label}</div>
        `;
        
        metricsGrid.appendChild(card);
    });
}

// Display grid map visualization
function displayGridMap(gridData) {
    gridMap.innerHTML = '';
    
    const gridSize = gridData.length;
    
    gridMap.style.gridTemplateColumns = `repeat(${gridSize}, 1fr)`;
    
    for (let i = 0; i < gridSize; i++) {
        for (let j = 0; j < gridSize; j++) {
            const value = gridData[i][j];
            
            const cell = document.createElement('div');
            cell.className = 'grid-cell';
            cell.title = `Off-type density: ${(value * 100).toFixed(1)}%`;
            
            // Color gradient from green (0) to red (1)
            const r = Math.floor(value * 255);
            const g = Math.floor((1 - value) * 200);
            const b = 50;
            
            cell.style.backgroundColor = `rgb(${r}, ${g}, ${b})`;
            
            gridMap.appendChild(cell);
        }
    }
}

// Display detailed performance metrics
function displayPerformanceMetrics(metrics) {
    performanceMetrics.innerHTML = '';
    
    const metricsHTML = `
        <div class="metrics-grid">
            <div class="metric-card">
                <h4><i class="fas fa-list-alt"></i> Confusion Matrix</h4>
                <div style="margin-top: 15px;">
                    <table style="width: 100%; border-collapse: collapse; text-align: center;">
                        <tr>
                            <th></th>
                            <th>Predicted Normal</th>
                            <th>Predicted Off-type</th>
                        </tr>
                        <tr>
                            <th>Actual Normal</th>
                            <td style="background: #d4edda; padding: 10px;">${metrics.confusion_matrix[0][0]}</td>
                            <td style="background: #f8d7da; padding: 10px;">${metrics.confusion_matrix[0][1]}</td>
                        </tr>
                        <tr>
                            <th>Actual Off-type</th>
                            <td style="background: #f8d7da; padding: 10px;">${metrics.confusion_matrix[1][0]}</td>
                            <td style="background: #d4edda; padding: 10px;">${metrics.confusion_matrix[1][1]}</td>
                        </tr>
                    </table>
                </div>
            </div>
            
            <div class="metric-card">
                <h4><i class="fas fa-chart-pie"></i> Distribution</h4>
                <div style="margin-top: 15px;">
                    <p>True Positives: ${metrics.confusion_matrix[1][1]}</p>
                    <p>False Positives: ${metrics.confusion_matrix[0][1]}</p>
                    <p>True Negatives: ${metrics.confusion_matrix[0][0]}</p>
                    <p>False Negatives: ${metrics.confusion_matrix[1][0]}</p>
                </div>
            </div>
            
            <div class="metric-card">
                <h4><i class="fas fa-calculator"></i> Calculations</h4>
                <div style="margin-top: 15px;">
                    <p>Accuracy: ${(metrics.accuracy * 100).toFixed(2)}%</p>
                    <p>Precision: ${(metrics.precision * 100).toFixed(2)}%</p>
                    <p>Recall: ${(metrics.recall * 100).toFixed(2)}%</p>
                    <p>F1-Score: ${((2 * metrics.precision * metrics.recall) / (metrics.precision + metrics.recall) * 100 || 0).toFixed(2)}%</p>
                </div>
            </div>
            
            <div class="metric-card">
                <h4><i class="fas fa-info-circle"></i> Model Info</h4>
                <div style="margin-top: 15px;">
                    <p><strong>Selected Model:</strong> ${selectedModel === 'random_forest' ? 'Random Forest' : 'CNN'}</p>
                    <p><strong>Patch Size:</strong> 32x32 pixels</p>
                    <p><strong>Detection Method:</strong> Patch-based Classification</p>
                    <p><strong>Output:</strong> Heatmap & Grid Analysis</p>
                </div>
            </div>
        </div>
    `;
    
    performanceMetrics.innerHTML = metricsHTML;
}

// Utility functions
function showStatus(message, type) {
    // Clear any existing status
    if (uploadStatus) {
        uploadStatus.innerHTML = '';
    }
    
    const statusDiv = document.createElement('div');
    statusDiv.className = `status-message status-${type}`;
    statusDiv.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        ${message}
    `;
    
    if (uploadStatus) {
        uploadStatus.appendChild(statusDiv);
    }
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (statusDiv.parentNode) {
            statusDiv.remove();
        }
    }, 5000);
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Initialize dashboard
function initDashboard() {
    console.log('Paddy Off-Type Detection Dashboard initialized');
    console.log('Backend API URL:', API_BASE_URL);
}

// Run initialization
initDashboard();