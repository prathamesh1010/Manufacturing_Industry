"""
Predictive Maintenance System - Main Application
A Flask-based web application for predicting Remaining Useful Life (RUL) of automotive components.
"""

from flask import Flask, render_template, request, jsonify
import joblib
# Optional heavy libs (kept out of Vercel bundle by removing from requirements)
try:
    import pandas as pd  # noqa: F401
    PANDAS_AVAILABLE = True
except Exception:
    PANDAS_AVAILABLE = False
try:
    import numpy as np  # noqa: F401
    NUMPY_AVAILABLE = True
except Exception:
    NUMPY_AVAILABLE = False
import os
import logging
import requests
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List
import traceback
import json
import sqlite3
# Optional sklearn import to avoid heavy deployment size on Vercel
try:
    from sklearn.ensemble import RandomForestRegressor  # noqa: F401
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False

from config import Config

# Import blueprints
from modules.fleet_dashboard import fleet_bp
from modules.analytics import analytics_bp
from modules.scheduler import scheduler_bp

# Suppress sklearn warnings
import warnings
from sklearn.exceptions import DataConversionWarning
warnings.filterwarnings('ignore', category=DataConversionWarning)
warnings.filterwarnings('ignore', category=UserWarning)

# Configure logging
# On Vercel, only use StreamHandler (no file logging due to read-only filesystem except /tmp)
if Config.IS_VERCEL:
    logging.basicConfig(
        level=Config.LOG_LEVEL,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )
else:
    # Ensure logs directory exists before setting up logging handlers
    Config.ensure_logs_directory()
    logging.basicConfig(
        level=Config.LOG_LEVEL,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(Config.LOG_FILE),
            logging.StreamHandler()
        ]
    )
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

# Register blueprints
app.register_blueprint(fleet_bp, url_prefix='/api/fleet')
app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
app.register_blueprint(scheduler_bp, url_prefix='/api/scheduler')


def clamp_sensor_value(component, sensor_type, value):
    """Check sensor value against config range and log warnings, but DON'T clamp. Returns (value, is_out_of_range, minval, maxval)."""
    ranges = Config.SENSOR_RANGES.get(component)
    if not ranges:
        # Try to fallback with partial component name match if needed
        for k in Config.SENSOR_RANGES:
            if k.lower() in component.lower():
                ranges = Config.SENSOR_RANGES[k]
                break
    if ranges:
        for sensorkey in ranges:
            if sensorkey.lower() in sensor_type.lower():
                minval, maxval = ranges[sensorkey]
                original = value
                # Log warning if out of expected range, but DON'T clamp
                if original < minval or original > maxval:
                    logger.info(f"Out-of-range value for {component}/{sensor_type}: {original} (expected: {minval}-{maxval}). Using as-is for prediction.")
                    return original, True, minval, maxval
                else:
                    return original, False, minval, maxval
    return value, False, None, None


class PredictiveMaintenanceAPI:
    """
    API class for handling predictive maintenance model operations.
    
    This class manages model loading, prediction operations, and handles
    feature preprocessing for the trained Random Forest model.
    """
    
    def __init__(self):
        """
        Initialize the Predictive Maintenance API.
        
        Loads the trained model and associated preprocessors from disk.
        """
        self.model = None
        self.scaler = None
        self.label_encoders = None
        self.feature_columns = None
        self.feature_importance = None
        self.model_metrics = {}
        self.is_loaded = False
        self.db_path = Config.DB_PATH
        self.init_database()
        self.load_model()
    
    def init_database(self):
        """Initialize SQLite database for storing prediction history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    vehicle_id TEXT,
                    component TEXT NOT NULL,
                    sensor_type TEXT NOT NULL,
                    sensor_value REAL NOT NULL,
                    usage_mileage REAL NOT NULL,
                    ambient_temp REAL NOT NULL,
                    error_codes TEXT NOT NULL,
                    failure_label INTEGER NOT NULL,
                    predicted_rul REAL NOT NULL,
                    predicted_rul_km REAL,
                    recommendation TEXT NOT NULL,
                    confidence REAL
                )
            ''')
            
            # Add predicted_rul_km column if it doesn't exist (migration)
            try:
                cursor.execute('ALTER TABLE predictions ADD COLUMN predicted_rul_km REAL')
                logger.info("Added predicted_rul_km column to existing database")
            except sqlite3.OperationalError:
                # Column already exists
                pass
            
            # Add vehicle_id column if it doesn't exist (migration)
            try:
                cursor.execute('ALTER TABLE predictions ADD COLUMN vehicle_id TEXT')
                logger.info("Added vehicle_id column to existing database")
            except sqlite3.OperationalError:
                # Column already exists
                pass
            
            # Add vehicle_category column if it doesn't exist (migration)
            try:
                cursor.execute('ALTER TABLE predictions ADD COLUMN vehicle_category TEXT')
                logger.info("Added vehicle_category column to existing database")
            except sqlite3.OperationalError:
                # Column already exists
                pass
            
            conn.commit()
            conn.close()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
    
    def load_model(self) -> bool:
        """
        Load the trained model and preprocessors from disk.
        
        Returns:
            bool: True if model loaded successfully, False otherwise
        """
        try:
            # If model missing and a remote MODEL_URL is provided, try to download to writable path
            if (not Config.MODEL_PATH.exists()) and getattr(Config, 'MODEL_URL', None):
                try:
                    os.makedirs(os.path.dirname(str(Config.MODEL_PATH)), exist_ok=True)
                    resp = requests.get(Config.MODEL_URL, timeout=60)
                    resp.raise_for_status()
                    with open(Config.MODEL_PATH, 'wb') as f:
                        f.write(resp.content)
                    logger.info(f"Downloaded model from MODEL_URL to {Config.MODEL_PATH}")
                except Exception as de:
                    logger.warning(f"Could not download model from MODEL_URL: {de}")

            if Config.MODEL_PATH.exists():
                logger.info(f"Loading model from {Config.MODEL_PATH}")
                model_data = joblib.load(Config.MODEL_PATH)
                self.model = model_data['model']
                self.scaler = model_data['scaler']
                self.label_encoders = model_data['label_encoders']
                self.feature_columns = model_data['feature_columns']
                
                # Extract feature importance if available
                if hasattr(self.model, 'feature_importances_'):
                    self.feature_importance = dict(zip(
                        self.feature_columns,
                        self.model.feature_importances_
                    ))
                
                # Load model metrics if available
                self.model_metrics = model_data.get('metrics', {})
                
                self.is_loaded = True
                logger.info("Model loaded successfully")
                logger.info(f"Model metrics: {self.model_metrics}")
                return True
            else:
                logger.warning(f"Model file not found at {Config.MODEL_PATH}")
                logger.warning("Please set MODEL_URL env var to a downloadable model, or train locally and upload.")
                return False
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            logger.error(traceback.format_exc())
            return False
    
    def predict_rul(self, input_data: Dict[str, Any], return_details: bool = False, vehicle_category: str = 'passenger_car') -> Any:
        """
        Predict Remaining Useful Life (RUL) based on input parameters.
        
        Args:
            input_data: Dictionary containing component data with keys:
                - Component: Component name
                - Sensor_Type: Type of sensor
                - Sensor_Value: Sensor reading
                - Usage_Mileage: Total usage mileage
                - Ambient_Temp: Ambient temperature
                - Error_Codes: Diagnostic error codes
                - Failure_Label: Failure status (0 or 1)
            return_details: If True, return detailed prediction with confidence intervals
            vehicle_category: Vehicle category for RUL calculation
        
        Returns:
            float or dict: Predicted RUL in hours (or detailed dict with confidence), or None if prediction fails
        """
        if not self.is_loaded:
            logger.error("Model not loaded. Cannot make predictions.")
            return None
            
        try:
            logger.info(f"Making prediction with input data: {input_data}")
            
            # Ensure Failure_Label is in input_data, default to 0
            if 'Failure_Label' not in input_data:
                input_data['Failure_Label'] = 0
            
            # Check sensor value ranges (for logging only, don't clamp)
            comp = input_data.get("Component", "")
            sensor_type = input_data.get("Sensor_Type", "")
            out_of_range_fields = {}
            if "Sensor_Value" in input_data and isinstance(input_data["Sensor_Value"], (int, float)):
                val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, sensor_type, input_data["Sensor_Value"])
                if is_out_of_range:
                    out_of_range_fields["Sensor_Value"] = {"value": val, "range": [vmin, vmax]}
                input_data["Sensor_Value"] = val
            # Optionally repeat for other sensors, e.g. Ambient_Temp (if range configured)
            if "Ambient_Temp" in input_data and isinstance(input_data["Ambient_Temp"], (int, float)):
                val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, "Temp (°C)", input_data["Ambient_Temp"])
                if is_out_of_range:
                    out_of_range_fields["Ambient_Temp"] = {"value": val, "range": [vmin, vmax]}
                input_data["Ambient_Temp"] = val
            
            # Create a DataFrame with the input data (requires pandas)
            if not PANDAS_AVAILABLE:
                raise RuntimeError('Pandas not available in this deployment. Predictions are disabled.')
            input_df = pd.DataFrame([input_data])
            
            # Encode categorical variables
            categorical_columns = ['Component', 'Sensor_Type', 'Error_Codes']
            for col in categorical_columns:
                if col in input_df.columns:
                    le = self.label_encoders.get(col)
                    if le is None:
                        logger.warning(f"Label encoder not found for {col}")
                        input_df[col] = 0
                        continue
                    
                    # Handle unseen labels gracefully
                    if input_data[col] in le.classes_:
                        input_df[col] = le.transform([input_data[col]])[0]
                    else:
                        logger.warning(f"Unseen label '{input_data[col]}' for {col}. Using default.")
                        input_df[col] = 0
            
            # Ensure all feature columns are present
            for col in self.feature_columns:
                if col not in input_df.columns:
                    logger.debug(f"Adding missing column {col} with default value")
                    input_df[col] = 0
            
            # Reorder columns to match training data
            input_df = input_df[self.feature_columns]
            
            # Scale numerical features
            numerical_features = ['Sensor_Value', 'Usage_Mileage', 'Ambient_Temp']
            input_numerical = self.scaler.transform(input_df[numerical_features])
            
            for i, col in enumerate(numerical_features):
                input_df[col] = input_numerical[:, i]
            
            # Make prediction
            prediction = self.model.predict(input_df)[0]
            
            # Calculate confidence using tree variance for Random Forest
            confidence = self._calculate_confidence(input_df)
            
            # Ensure non-negative RUL
            rul = max(0, round(prediction, 2))
            rul_km, min_rul_km, max_rul_km = self._calculate_rul_km(rul, vehicle_category)
            
            if return_details:
                min_rul = max(0, round(rul - (rul * (1 - confidence)), 2))
                max_rul = round(rul + (rul * (1 - confidence)), 2)
                result = {
                    'rul': rul,
                    'rul_km': rul_km,
                    'min_rul_km': min_rul_km,
                    'max_rul_km': max_rul_km,
                    'confidence': confidence,
                    'confidence_level': self._get_confidence_level(confidence),
                    'min_rul': min_rul,
                    'max_rul': max_rul
                }
                if out_of_range_fields:
                    result['out_of_range_fields'] = out_of_range_fields
                return result
            
            logger.info(f"Predicted RUL: {rul} hours ({rul_km} km) (confidence: {confidence:.2f})")
            
            return rul
            
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            logger.error(traceback.format_exc())
            return None
    
    def _calculate_confidence(self, input_df) -> float:
        """
        Calculate prediction confidence based on tree variance.
        
        Args:
            input_df: Preprocessed input data
            
        Returns:
            float: Confidence score between 0 and 1
        """
        if not hasattr(self.model, 'estimators_'):
            return 0.5  # Default confidence
        
        try:
            # Get predictions from all trees
            preds = [float(tree.predict(input_df)[0]) for tree in self.model.estimators_]
            
            # Calculate coefficient of variation as confidence measure (pure Python)
            n = len(preds)
            if n == 0:
                return 0.5
            mean_pred = sum(preds) / n
            var = (sum((p - mean_pred) ** 2 for p in preds) / n) if n > 0 else 0
            std_dev = var ** 0.5
            
            if mean_pred == 0:
                return 0.5
            
            cv = abs(std_dev / mean_pred) if mean_pred != 0 else 0
            confidence = max(0, min(1, 1 - cv))  # Inverse CV as confidence
            
            return confidence
            
        except Exception:
            return 0.5
    
    def _get_confidence_level(self, confidence: float) -> str:
        """Convert confidence score to level string"""
        if confidence >= 0.8:
            return "HIGH"
        elif confidence >= 0.6:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_rul_km(self, rul_hours: float, vehicle_category: str = 'passenger_car') -> Tuple[float, float, float]:
        """
        Convert RUL from hours to kilometers using vehicle category-specific calculations.
        
        Args:
            rul_hours: Remaining Useful Life in hours
            vehicle_category: Vehicle category key from Config.VEHICLE_CATEGORIES
            
        Returns:
            Tuple[float, float, float]: (rul_km, min_rul_km, max_rul_km)
        """
        # Get category configuration
        category_config = Config.VEHICLE_CATEGORIES.get(vehicle_category, Config.VEHICLE_CATEGORIES['passenger_car'])
        
        # Apply category-specific multiplier to RUL hours
        adjusted_rul_hours = rul_hours * category_config['rul_multiplier']
        
        # Convert to kilometers using category-specific speed
        avg_speed = category_config['avg_speed_kmh']
        rul_km = adjusted_rul_hours * avg_speed
        
        # Calculate min/max range (±10% variation)
        min_rul_km = rul_km * 0.9
        max_rul_km = rul_km * 1.1
        
        return round(rul_km, 2), round(min_rul_km, 2), round(max_rul_km, 2)
    
    def save_prediction(self, input_data: Dict, predicted_rul: float, predicted_rul_km: float, recommendation: str, confidence: float, vehicle_id: str = None, vehicle_category: str = 'passenger_car'):
        """Save prediction to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO predictions (
                    timestamp, vehicle_id, vehicle_category, component, sensor_type, sensor_value,
                    usage_mileage, ambient_temp, error_codes, failure_label,
                    predicted_rul, predicted_rul_km, recommendation, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                vehicle_id or input_data.get('Vehicle_ID', 'Unknown'),
                vehicle_category,
                input_data.get('Component', ''),
                input_data.get('Sensor_Type', ''),
                input_data.get('Sensor_Value', 0),
                input_data.get('Usage_Mileage', 0),
                input_data.get('Ambient_Temp', 0),
                input_data.get('Error_Codes', ''),
                input_data.get('Failure_Label', 0),
                predicted_rul,
                predicted_rul_km,
                recommendation,
                confidence
            ))
            conn.commit()
            conn.close()
            logger.debug("Prediction saved to database")
        except Exception as e:
            logger.error(f"Error saving prediction: {e}")
    
    def get_prediction_history(self, limit: int = 50) -> List[Dict]:
        """Retrieve prediction history from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM predictions 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            conn.close()
            
            columns = ['id', 'timestamp', 'vehicle_id', 'component', 'sensor_type', 'sensor_value',
                      'usage_mileage', 'ambient_temp', 'error_codes', 'failure_label',
                      'predicted_rul', 'predicted_rul_km', 'recommendation', 'confidence']
            
            history = [dict(zip(columns, row)) for row in rows]
            return history
        except Exception as e:
            logger.error(f"Error retrieving prediction history: {e}")
            return []
    
    def get_recommendation(self, rul: float) -> Tuple[str, str]:
        """
        Determine maintenance recommendation based on predicted RUL.
        
        Args:
            rul: Predicted Remaining Useful Life in hours
        
        Returns:
            Tuple[str, str]: (recommendation text, alert level)
        """
        if rul < Config.CRITICAL_RUL_THRESHOLD:
            return (
                "CRITICAL - Immediate maintenance required!",
                "danger"
            )
        elif rul < Config.WARNING_RUL_THRESHOLD:
            return (
                "WARNING - Schedule maintenance soon",
                "warning"
            )
        else:
            return (
                "NORMAL - Regular monitoring recommended",
                "success"
            )

# Initialize the API
pm_api = PredictiveMaintenanceAPI()


@app.route('/')
def index():
    """Render the multi-tab dashboard"""
    logger.info("Dashboard accessed")
    return render_template('multi_tab.html')


@app.route('/batch')
def batch_dashboard():
    """Render the batch analysis dashboard"""
    logger.info("Batch dashboard accessed")
    return render_template('batch_dashboard.html')

@app.route('/old')
def old_index():
    """Original single-page interface"""
    logger.info("Old home page accessed")
    
    stats = {}
    try:
        history = pm_api.get_prediction_history(limit=100)
        if history:
            ruls = [h['predicted_rul'] for h in history]
            avg = (sum(ruls) / len(ruls)) if ruls else 0
            stats = {
                'total_predictions': len(history),
                'avg_rul': round(avg, 1) if ruls else 0,
                'critical_components': sum(1 for r in ruls if r < 50),
                'recent_activity': len(history)
            }
    except Exception as e:
        logger.debug(f"Could not load stats: {e}")
    
    return render_template('index.html', stats=stats)


@app.route('/predict', methods=['POST'])
def predict():
    """
    Predict RUL based on form input.
    
    Returns:
        JSON response with prediction results or error message
    """
    try:
        logger.info("Prediction request received")
        start_time = datetime.now()
        
        # Get form data
        vehicle_id = request.form.get('vehicle_id', 'Unknown')
        vehicle_category = request.form.get('vehicle_category', 'passenger_car')
        component = request.form.get('component')
        sensor_type = request.form.get('sensor_type')
        sensor_value = request.form.get('sensor_value')
        usage_mileage = request.form.get('usage_mileage')
        ambient_temp = request.form.get('ambient_temp')
        error_codes = request.form.get('error_codes')
        
        # Optional failure label (defaults to 0)
        failure_label = int(request.form.get('failure_label', 0))
        
        # Validate all required fields are present
        if not all([component, sensor_type, sensor_value, usage_mileage, 
                   ambient_temp, error_codes]):
            logger.warning("Missing required fields in prediction request")
            return jsonify({
                'success': False,
                'error': 'All fields are required. Please fill in all inputs.'
            }), 400
        
        # Convert and validate numeric fields
        try:
            sensor_value = float(sensor_value)
            usage_mileage = float(usage_mileage)
            ambient_temp = float(ambient_temp)
        except (ValueError, TypeError) as ve:
            logger.error(f"Invalid numeric input: {ve}")
            return jsonify({
                'success': False,
                'error': 'Invalid numeric values. Please check sensor value, mileage, and temperature.'
            }), 400
        
        # Create input dictionary
        input_data = {
            'Component': component,
            'Sensor_Type': sensor_type,
            'Sensor_Value': sensor_value,
            'Usage_Mileage': usage_mileage,
            'Ambient_Temp': ambient_temp,
            'Error_Codes': error_codes,
            'Failure_Label': failure_label
        }
        
        # Check sensor value ranges (for logging only, don't clamp)
        comp = input_data.get("Component", "")
        sensor_type = input_data.get("Sensor_Type", "")
        out_of_range_fields = {}
        if "Sensor_Value" in input_data and isinstance(input_data["Sensor_Value"], (int, float)):
            val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, sensor_type, input_data["Sensor_Value"])
            if is_out_of_range:
                out_of_range_fields["Sensor_Value"] = {"value": val, "range": [vmin, vmax]}
            input_data["Sensor_Value"] = val
        # Optionally repeat for other sensors, e.g. Ambient_Temp (if range configured)
        if "Ambient_Temp" in input_data and isinstance(input_data["Ambient_Temp"], (int, float)):
            val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, "Temp (°C)", input_data["Ambient_Temp"])
            if is_out_of_range:
                out_of_range_fields["Ambient_Temp"] = {"value": val, "range": [vmin, vmax]}
            input_data["Ambient_Temp"] = val
        
        # Make prediction with detailed results
        prediction_result = pm_api.predict_rul(input_data, return_details=True, vehicle_category=vehicle_category)
        
        if prediction_result is not None:
            predicted_rul = prediction_result['rul']
            predicted_rul_km = prediction_result['rul_km']
            confidence = prediction_result['confidence']
            
            # Get maintenance recommendation
            recommendation, alert_level = pm_api.get_recommendation(predicted_rul)
            
            # Save prediction to database
            pm_api.save_prediction(input_data, predicted_rul, predicted_rul_km, recommendation, confidence, vehicle_id, vehicle_category)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.info(f"Prediction completed in {processing_time:.3f}s. RUL: {predicted_rul} hours ({predicted_rul_km} km) (confidence: {confidence:.2f})")
            
            response = {
                'success': True,
                'predicted_rul': predicted_rul,
                'predicted_rul_km': predicted_rul_km,
                'confidence': confidence,
                'confidence_level': prediction_result['confidence_level'],
                'min_rul': prediction_result['min_rul'],
                'max_rul': prediction_result['max_rul'],
                'min_rul_km': prediction_result['min_rul_km'],
                'max_rul_km': prediction_result['max_rul_km'],
                'recommendation': recommendation,
                'alert_level': alert_level,
                'input_data': input_data,
                'timestamp': datetime.now().isoformat(),
                'processing_time': round(processing_time, 3)
            }
            
            # Add feature importance if available
            if pm_api.feature_importance:
                response['feature_importance'] = pm_api.feature_importance
            
            if out_of_range_fields:
                response['out_of_range_fields'] = out_of_range_fields
            
            return jsonify(response)
        else:
            logger.error("Prediction returned None")
            return jsonify({
                'success': False,
                'error': 'Prediction failed. Please check your inputs and try again.'
            }), 500
            
    except ValueError as e:
        logger.error(f"Value error in prediction: {e}")
        return jsonify({
            'success': False,
            'error': f'Invalid input: {str(e)}'
        }), 400
    except Exception as e:
        logger.error(f"Unexpected error in prediction: {e}")
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500

@app.route('/get_components', methods=['GET'])
def get_components():
    """
    Get available components from the dataset.
    
    Returns:
        JSON array of available component names
    """
    components = [
        'Engine Block', 'Transmission', 'Brake System', 'Battery',
        'Clutch System', 'Suspension', 'Fuel System', 'Alternator',
        'Turbocharger', 'Drive Belts', 'Steering System', 'Starter', 'ECU'
    ]
    logger.debug(f"Returning {len(components)} components")
    return jsonify(components)


@app.route('/get_sensor_types', methods=['GET'])
def get_sensor_types():
    """
    Get available sensor types from the dataset.
    
    Returns:
        JSON array of available sensor types
    """
    sensor_types = [
        'Temp (°C)', 'Pressure (PSI)', 'Voltage (V)', 'Current (A)',
        'Vibration (Hz)', 'Speed (RPM)', 'Load (kg)', 'Flow (L/min)',
        'Torque (Nm)', 'Response Time (ms)', 'Wear (%)'
    ]
    logger.debug(f"Returning {len(sensor_types)} sensor types")
    return jsonify(sensor_types)


@app.route('/get_error_codes', methods=['GET'])
def get_error_codes():
    """
    Get available error codes from the dataset.
    
    Returns:
        JSON array of available error codes
    """
    error_codes = ['Unknown', 'C1234', 'P0420', 'P0562', 'P0301', 'U0100']
    logger.debug(f"Returning {len(error_codes)} error codes")
    return jsonify(error_codes)


@app.route('/batch_predict_all', methods=['POST'])
def batch_predict_all_components():
    """
    Predict RUL for all 13 components using dataset values.
    
    Returns:
        JSON with predictions for all components
    """
    try:
        # Check if dataset file exists (may not be available on Vercel)
        if not Config.DATASET_PATH.exists():
            return jsonify({
                'success': False,
                'error': 'Dataset file not available on this deployment. Use individual component prediction instead.',
                'message': 'The CSV dataset is excluded from Vercel deployment to reduce size. Please use POST /predict for individual predictions.'
            }), 503
        
        # Read the dataset
        if not PANDAS_AVAILABLE:
            return jsonify({'success': False, 'error': 'Pandas not available on this deployment.'}), 503
        df = pd.read_csv(Config.DATASET_PATH)
        
        # Get latest entry for each component
        components = df['Component'].unique()
        results = []
        
        for component in components:
            component_data = df[df['Component'] == component].iloc[-1]  # Get latest entry
            
            input_data = {
                'Component': component,
                'Sensor_Type': component_data['Sensor_Type'],
                'Sensor_Value': float(component_data['Sensor_Value']),
                'Usage_Mileage': float(component_data['Usage_Mileage']),
                'Ambient_Temp': float(component_data['Ambient_Temp']),
                'Error_Codes': str(component_data['Error_Codes']),
                'Failure_Label': int(component_data['Failure_Label'])
            }
            # Check sensor value ranges for batch
            comp = input_data.get("Component", "")
            sensor_type = input_data.get("Sensor_Type", "")
            out_of_range_fields = {}
            if "Sensor_Value" in input_data:
                val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, sensor_type, input_data["Sensor_Value"])
                if is_out_of_range:
                    out_of_range_fields["Sensor_Value"] = {"value": val, "range": [vmin, vmax]}
                input_data["Sensor_Value"] = val
            if "Ambient_Temp" in input_data:
                val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, "Temp (°C)", input_data["Ambient_Temp"])
                if is_out_of_range:
                    out_of_range_fields["Ambient_Temp"] = {"value": val, "range": [vmin, vmax]}
                input_data["Ambient_Temp"] = val
            
            # Make prediction
            prediction = pm_api.predict_rul(input_data, return_details=True)
            
            if prediction:
                result = {
                    'component': component,
                    **prediction
                }
                if out_of_range_fields:
                    result['out_of_range_fields'] = out_of_range_fields
                results.append(result)
        
        return jsonify({
            'success': True,
            'data': results,
            'count': len(results)
        })
        
    except Exception as e:
        logger.error(f"Error in batch prediction: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint.
    
    Returns:
        JSON response indicating service health status
    """
    status = {
        'status': 'healthy',
        'model_loaded': pm_api.is_loaded,
        'timestamp': datetime.now().isoformat()
    }
    
    if not pm_api.is_loaded:
        status['status'] = 'degraded'
        status['warning'] = 'Model not loaded. Service operational but predictions unavailable.'
    
    # Add model metrics if available
    if pm_api.model_metrics:
        status['model_metrics'] = pm_api.model_metrics
    
    return jsonify(status)


@app.route('/history', methods=['GET'])
def get_history():
    """
    Get prediction history.
    
    Query params:
        limit: Number of records to return (default: 50)
    
    Returns:
        JSON array of historical predictions
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        history = pm_api.get_prediction_history(limit)
        logger.info(f"Returning {len(history)} prediction records")
        return jsonify({
            'success': True,
            'count': len(history),
            'data': history
        })
    except Exception as e:
        logger.error(f"Error retrieving history: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/batch_predict', methods=['POST'])
def batch_predict():
    """
    Perform batch predictions on multiple records.
    
    Expects JSON array of component data objects.
    
    Returns:
        JSON array of prediction results
    """
    try:
        data = request.get_json()
        if not data or 'records' not in data:
            return jsonify({
                'success': False,
                'error': 'Invalid request. Expected JSON with "records" array.'
            }), 400
        
        records = data['records']
        if not isinstance(records, list):
            return jsonify({
                'success': False,
                'error': 'Records must be an array.'
            }), 400
        
        results = []
        vehicle_category = data.get('vehicle_category', 'passenger_car')  # Get vehicle category from request
        
        for idx, record in enumerate(records):
            try:
                # Check sensor value ranges in bulk upload
                comp = record.get("Component", "")
                sensor_type = record.get("Sensor_Type", "")
                out_of_range_fields = {}
                if "Sensor_Value" in record:
                    val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, sensor_type, record["Sensor_Value"])
                    if is_out_of_range:
                        out_of_range_fields["Sensor_Value"] = {"value": val, "range": [vmin, vmax]}
                    record["Sensor_Value"] = val
                if "Ambient_Temp" in record:
                    val, is_out_of_range, vmin, vmax = clamp_sensor_value(comp, "Temp (°C)", record["Ambient_Temp"])
                    if is_out_of_range:
                        out_of_range_fields["Ambient_Temp"] = {"value": val, "range": [vmin, vmax]}
                    record["Ambient_Temp"] = val
                
                prediction_result = pm_api.predict_rul(record, return_details=True, vehicle_category=vehicle_category)
                if prediction_result:
                    batch_result = {
                        'success': True,
                        'record_index': idx,
                        **prediction_result
                    }
                    if out_of_range_fields:
                        batch_result['out_of_range_fields'] = out_of_range_fields
                    results.append(batch_result)
                else:
                    results.append({
                        'success': False,
                        'record_index': idx,
                        'error': 'Prediction failed'
                    })
            except Exception as e:
                logger.error(f"Error predicting record {idx}: {e}")
                results.append({
                    'success': False,
                    'record_index': idx,
                    'error': str(e)
                })
        
        return jsonify({
            'success': True,
            'total': len(records),
            'successful': sum(1 for r in results if r.get('success')),
            'results': results
        })
        
    except Exception as e:
        logger.error(f"Batch prediction error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/stats', methods=['GET'])
def get_statistics():
    """
    Get prediction statistics and analytics.
    
    Returns:
        JSON object with statistical information
    """
    try:
        history = pm_api.get_prediction_history(limit=1000)
        
        if not history:
            return jsonify({
                'success': True,
                'message': 'No prediction history available'
            })
        
        # Calculate statistics
        ruls = [h['predicted_rul'] for h in history]
        confidences = [h.get('confidence', 0.5) for h in history if h.get('confidence')]
        
        avg = (sum(ruls) / len(ruls)) if ruls else 0
        sorted_r = sorted(ruls)
        median = (sorted_r[len(sorted_r)//2] if len(sorted_r) % 2 == 1 else (sorted_r[len(sorted_r)//2 - 1] + sorted_r[len(sorted_r)//2]) / 2) if ruls else 0
        conf_avg = (sum(confidences) / len(confidences)) if confidences else 0
        variance = (sum((x - avg) ** 2 for x in ruls) / len(ruls)) if ruls else 0
        std_dev = variance ** 0.5
        stats = {
            'total_predictions': len(history),
            'average_rul': round(avg, 2) if ruls else 0,
            'min_rul': round(min(ruls), 2) if ruls else 0,
            'max_rul': round(max(ruls), 2) if ruls else 0,
            'median_rul': round(median, 2) if ruls else 0,
            'average_confidence': round(conf_avg, 2) if confidences else 0,
            'std_dev': round(std_dev, 2) if ruls else 0
        }
        
        # Health distribution
        stats['health_distribution'] = {
            'critical': sum(1 for r in ruls if r < 50),
            'warning': sum(1 for r in ruls if 50 <= r < 200),
            'normal': sum(1 for r in ruls if r >= 200)
        }
        
        # Count recommendations
        recommendations = {}
        for h in history:
            rec = h.get('recommendation', '')
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        stats['recommendations'] = recommendations
        
        # Count by component
        components = {}
        for h in history:
            comp = h.get('component', '')
            components[comp] = components.get(comp, 0) + 1
        
        stats['by_component'] = components
        
        logger.info("Statistics calculated")
        return jsonify({
            'success': True,
            'statistics': stats
        })
        
    except Exception as e:
        logger.error(f"Error calculating statistics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/vehicles', methods=['GET'])
def get_vehicles():
    """
    Get list of all vehicles with their latest status.
    
    Returns:
        JSON with list of vehicles and their component counts
    """
    try:
        conn = sqlite3.connect(pm_api.db_path)
        cursor = conn.cursor()
        
        # Get all unique vehicles with their latest predictions
        cursor.execute('''
            SELECT 
                vehicle_id,
                COUNT(DISTINCT component) as component_count,
                MIN(predicted_rul) as min_rul,
                MIN(predicted_rul_km) as min_rul_km,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MAX(timestamp) as last_updated,
                vehicle_category
            FROM predictions
            WHERE vehicle_id IS NOT NULL AND vehicle_id != 'Unknown'
            GROUP BY vehicle_id
            ORDER BY vehicle_id
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        vehicles = []
        for row in rows:
            vehicle_id, comp_count, min_rul, min_rul_km, avg_rul, avg_rul_km, last_updated, vehicle_category = row
            
            # Determine health status based on minimum RUL
            if min_rul < 100:
                status = 'CRITICAL'
                status_color = 'danger'
            elif min_rul < 200:
                status = 'WARNING'
                status_color = 'warning'
            else:
                status = 'HEALTHY'
                status_color = 'success'
            
            vehicles.append({
                'vehicle_id': vehicle_id,
                'component_count': comp_count,
                'min_rul': round(min_rul, 2) if min_rul else 0,
                'min_rul_km': round(min_rul_km, 2) if min_rul_km else 0,
                'avg_rul': round(avg_rul, 2) if avg_rul else 0,
                'avg_rul_km': round(avg_rul_km, 2) if avg_rul_km else 0,
                'last_updated': last_updated,
                'status': status,
                'status_color': status_color,
                'vehicle_category': vehicle_category or 'passenger_car'
            })
        
        return jsonify({
            'success': True,
            'count': len(vehicles),
            'vehicles': vehicles
        })
        
    except Exception as e:
        logger.error(f"Error getting vehicles: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/vehicle-categories', methods=['GET'])
def get_vehicle_categories():
    """
    Get list of available vehicle categories with their configurations.
    
    Returns:
        JSON with list of vehicle categories and their properties
    """
    try:
        categories = []
        for key, config in Config.VEHICLE_CATEGORIES.items():
            categories.append({
                'key': key,
                'name': config['name'],
                'description': config['description'],
                'avg_speed_kmh': config['avg_speed_kmh'],
                'rul_multiplier': config['rul_multiplier']
            })
        
        return jsonify({
            'success': True,
            'count': len(categories),
            'categories': categories
        })
        
    except Exception as e:
        logger.error(f"Error getting vehicle categories: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/vehicle/<vehicle_id>', methods=['GET'])
def get_vehicle_details(vehicle_id):
    """
    Get detailed component information for a specific vehicle.
    
    Args:
        vehicle_id: Vehicle identifier
    
    Returns:
        JSON with all components and their latest predictions for the vehicle
    """
    try:
        conn = sqlite3.connect(pm_api.db_path)
        cursor = conn.cursor()
        
        # Get latest prediction for each component of this vehicle
        cursor.execute('''
            SELECT 
                component,
                sensor_type,
                sensor_value,
                usage_mileage,
                ambient_temp,
                error_codes,
                predicted_rul,
                predicted_rul_km,
                recommendation,
                confidence,
                timestamp
            FROM predictions
            WHERE vehicle_id = ?
            AND id IN (
                SELECT MAX(id)
                FROM predictions
                WHERE vehicle_id = ?
                GROUP BY component
            )
            ORDER BY predicted_rul ASC
        ''', (vehicle_id, vehicle_id))
        
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return jsonify({
                'success': False,
                'error': f'No data found for vehicle {vehicle_id}'
            }), 404
        
        components = []
        for row in rows:
            comp, sensor_type, sensor_val, mileage, temp, errors, rul, rul_km, rec, conf, ts = row
            components.append({
                'component': comp,
                'sensor_type': sensor_type,
                'sensor_value': sensor_val,
                'usage_mileage': mileage,
                'ambient_temp': temp,
                'error_codes': errors,
                'predicted_rul': round(rul, 2),
                'predicted_rul_km': round(rul_km, 2) if rul_km else 0,
                'recommendation': rec,
                'confidence': round(conf, 2) if conf else 0,
                'timestamp': ts
            })
        
        # Calculate overall vehicle status
        min_rul = min(c['predicted_rul'] for c in components)
        if min_rul < 100:
            overall_status = 'CRITICAL'
        elif min_rul < 200:
            overall_status = 'WARNING'
        else:
            overall_status = 'HEALTHY'
        
        return jsonify({
            'success': True,
            'vehicle_id': vehicle_id,
            'component_count': len(components),
            'overall_status': overall_status,
            'min_rul': min_rul,
            'components': components
        })
        
    except Exception as e:
        logger.error(f"Error getting vehicle details: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/health_score/<component>', methods=['GET'])
def get_health_score(component):
    """
    Get health score for a specific component type.
    
    Returns:
        JSON object with component health score and insights
    """
    try:
        history = pm_api.get_prediction_history(limit=1000)
        
        # Filter by component
        component_history = [h for h in history if h.get('component', '').lower() == component.lower()]
        
        if not component_history:
            return jsonify({
                'success': False,
                'message': f'No data available for {component}'
            }), 404
        
        ruls = [h['predicted_rul'] for h in component_history]
        avg_rul = (sum(ruls) / len(ruls)) if ruls else 0
        
        # Calculate health score (0-100)
        # Higher is better
        health_score = min(100, max(0, (avg_rul / 500) * 100))
        
        # Determine health status
        if health_score >= 70:
            status = 'EXCELLENT'
            color = 'success'
        elif health_score >= 40:
            status = 'GOOD'
            color = 'info'
        elif health_score >= 20:
            status = 'FAIR'
            color = 'warning'
        else:
            status = 'POOR'
            color = 'danger'
        
        response = {
            'success': True,
            'component': component,
            'health_score': round(health_score, 1),
            'status': status,
            'color': color,
            'avg_rul': round(avg_rul, 2),
            'sample_size': len(component_history),
            'recommendation': f'Component health is {status.lower()}. Average RUL: {round(avg_rul, 1)} hours'
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error calculating health score: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/train_model', methods=['GET'])
def train_model():
    """
    Train the predictive maintenance model.
    
    Returns:
        JSON response with training results
    """
    try:
        logger.info("Model training requested")
        
        import subprocess
        result = subprocess.run(
            ['python', 'model_training.py'], 
            capture_output=True, 
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode == 0:
            logger.info("Model training completed successfully")
            
            # Reload the model
            pm_api.load_model()
            
            return jsonify({
                'success': True,
                'message': 'Model trained successfully!',
                'output': result.stdout
            })
        else:
            logger.error(f"Model training failed: {result.stderr}")
            return jsonify({
                'success': False,
                'error': 'Training failed',
                'output': result.stderr
            }), 500
            
    except subprocess.TimeoutExpired:
        logger.error("Model training timed out")
        return jsonify({
            'success': False,
            'error': 'Training timed out'
        }), 504
    except Exception as e:
        logger.error(f"Error during model training: {e}")
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    """
    Application entry point.
    
    Main function to run the Flask development server.
    """
    # Check if model exists
    if not pm_api.is_loaded:
        logger.warning("=" * 60)
        logger.warning("WARNING: Model not loaded!")
        logger.warning("Please train the model first by:")
        logger.warning("  1. Visiting /train_model in your browser")
        logger.warning("  2. Running: python model_training.py")
        logger.warning("=" * 60)
    else:
        logger.info("=" * 60)
        logger.info("Predictive Maintenance System")
        logger.info("Status: Ready")
        logger.info(f"Server: http://{Config.HOST}:{Config.PORT}")
        logger.info("=" * 60)
    
    # Run the Flask application
    app.run(
        debug=Config.DEBUG,
        host=Config.HOST,
        port=Config.PORT
    )