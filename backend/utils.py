import cv2
import numpy as np
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import matplotlib.pyplot as plt
import json
from PIL import Image

class PatchProcessor:
    """Handles patch-based processing of paddy field images"""
    
    def __init__(self, patch_size=32):
        self.patch_size = patch_size
        
        # Simulated trained models (in production, load pre-trained models)
        self.rf_model = None
        self.cnn_model = None
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize ML/DL models"""
        # Random Forest Model
        self.rf_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        
        # CNN Model
        self.cnn_model = keras.Sequential([
            layers.Conv2D(32, (3, 3), activation='relu', input_shape=(self.patch_size, self.patch_size, 3)),
            layers.MaxPooling2D((2, 2)),
            layers.Conv2D(64, (3, 3), activation='relu'),
            layers.MaxPooling2D((2, 2)),
            layers.Flatten(),
            layers.Dense(64, activation='relu'),
            layers.Dense(2, activation='softmax')  # 2 classes: normal, off-type
        ])
        
        self.cnn_model.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
    
    def extract_patches(self, image):
        """Extract patches from image for classification"""
        height, width = image.shape[:2]
        patches = []
        positions = []
        
        for y in range(0, height - self.patch_size, self.patch_size):
            for x in range(0, width - self.patch_size, self.patch_size):
                patch = image[y:y+self.patch_size, x:x+self.patch_size]
                patches.append(patch)
                positions.append((x, y))
        
        return np.array(patches), positions
    
    def process_image_rf(self, image_path):
        """Process image using Random Forest"""
        # Load image
        image = cv2.imread(image_path)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Extract patches
        patches, positions = self.extract_patches(image)
        
        # Generate synthetic features for demo
        # In production, use actual trained features
        features = []
        for patch in patches:
            # Simple color-based features
            hsv = cv2.cvtColor(patch, cv2.COLOR_RGB2HSV)
            features.append([
                np.mean(patch[:,:,0]),  # R mean
                np.mean(patch[:,:,1]),  # G mean
                np.mean(patch[:,:,2]),  # B mean
                np.mean(hsv[:,:,0]),    # H mean
                np.std(patch[:,:,0]),   # R std
                np.std(patch[:,:,1]),   # G std
            ])
        
        features = np.array(features)
        
        # Generate predictions (simulated for demo)
        # In production: predictions = self.rf_model.predict(features)
        np.random.seed(42)
        predictions = np.random.choice([0, 1], size=len(features), p=[0.7, 0.3])
        
        return self._generate_output(image, predictions, positions)
    
    def process_image_cnn(self, image_path):
        """Process image using CNN"""
        # Load image
        image = cv2.imread(image_path)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Extract patches
        patches, positions = self.extract_patches(image)
        
        # Normalize patches
        patches_norm = patches.astype('float32') / 255.0
        
        # Generate predictions (simulated for demo)
        # In production: predictions = self.cnn_model.predict(patches_norm)
        np.random.seed(42)
        predictions = np.random.choice([0, 1], size=len(patches), p=[0.65, 0.35])
        
        return self._generate_output(image, predictions, positions)
    
    def _generate_output(self, original_image, predictions, positions):
        """Generate visualization and metrics"""
        # Create mask
        mask = np.zeros(original_image.shape[:2], dtype=np.uint8)
        heatmap = np.zeros(original_image.shape[:2], dtype=np.float32)
        
        for (x, y), pred in zip(positions, predictions):
            if pred == 1:  # Off-type
                mask[y:y+self.patch_size, x:x+self.patch_size] = 1
                heatmap[y:y+self.patch_size, x:x+self.patch_size] = 1
        
        # Create highlighted image
        highlighted = original_image.copy()
        highlight_color = [255, 0, 0]  # Red for off-type
        
        for y in range(mask.shape[0]):
            for x in range(mask.shape[1]):
                if mask[y, x] == 1:
                    highlighted[y, x] = highlighted[y, x] * 0.5 + np.array(highlight_color) * 0.5
        
        # Generate metrics (simulated for demo)
        metrics = self._calculate_metrics(predictions)
        
        # Create grid map
        grid_map = self._create_grid_map(mask)
        
        return {
            'original': original_image,
            'highlighted': highlighted,
            'mask': mask,
            'heatmap': heatmap,
            'grid_map': grid_map,
            'metrics': metrics,
            'predictions': predictions.tolist()
        }
    
    def _calculate_metrics(self, predictions):
        """Calculate evaluation metrics (simulated for demo)"""
        # Simulated ground truth
        np.random.seed(42)
        y_true = np.random.choice([0, 1], size=len(predictions), p=[0.75, 0.25])
        y_pred = np.array(predictions)
        
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, zero_division=0)
        recall = recall_score(y_true, y_pred, zero_division=0)
        
        # Calculate IoU
        intersection = np.logical_and(y_true, y_pred).sum()
        union = np.logical_or(y_true, y_pred).sum()
        iou = intersection / union if union > 0 else 0
        
        # Confusion matrix
        cm = confusion_matrix(y_true, y_pred)
        
        return {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'iou': float(iou),
            'confusion_matrix': cm.tolist()
        }
    
    def _create_grid_map(self, mask):
        """Create grid-based field health map"""
        grid_size = 8
        h, w = mask.shape
        grid_h, grid_w = h // grid_size, w // grid_size
        
        grid_map = np.zeros((grid_size, grid_size))
        
        for i in range(grid_size):
            for j in range(grid_size):
                y_start = i * grid_h
                y_end = (i + 1) * grid_h if i < grid_size - 1 else h
                x_start = j * grid_w
                x_end = (j + 1) * grid_w if j < grid_size - 1 else w
                
                grid_slice = mask[y_start:y_end, x_start:x_end]
                grid_map[i, j] = np.mean(grid_slice)
        
        return grid_map.tolist()
    
    def save_results(self, output_data, output_dir="results"):
        """Save processing results"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save images
        cv2.imwrite(os.path.join(output_dir, "highlighted.jpg"),
                   cv2.cvtColor(output_data['highlighted'], cv2.COLOR_RGB2BGR))
        
        # Save metrics as JSON
        with open(os.path.join(output_dir, "metrics.json"), 'w') as f:
            json.dump(output_data['metrics'], f, indent=4)
        
        # Save grid map
        plt.figure(figsize=(8, 8))
        plt.imshow(output_data['grid_map'], cmap='RdYlGn_r', vmin=0, vmax=1)
        plt.colorbar(label='Off-type Density')
        plt.title('Field Health Grid Map')
        plt.savefig(os.path.join(output_dir, "grid_map.png"))
        plt.close()
        
        # Save confusion matrix
        plt.figure(figsize=(6, 6))
        cm = np.array(output_data['metrics']['confusion_matrix'])
        plt.imshow(cm, cmap='Blues')
        plt.colorbar()
        plt.title('Confusion Matrix')
        plt.xlabel('Predicted')
        plt.ylabel('Actual')
        plt.savefig(os.path.join(output_dir, "confusion_matrix.png"))
        plt.close()
        
        return output_dir