"""
Configuration file for the Predictive Maintenance System
"""
import os
from pathlib import Path

class Config:
    """Application configuration"""
    
    # Base directory
    BASE_DIR = Path(__file__).parent

    # Detect Vercel serverless environment (read-only filesystem except /tmp)
    IS_VERCEL = os.getenv('VERCEL', '') != '' or os.getenv('VERCEL_ENV', '') != ''
    DATA_DIR = Path('/tmp') if IS_VERCEL else BASE_DIR
    # Ensure /tmp directory exists on Vercel
    if IS_VERCEL:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Model configuration
    # On Vercel, store/download the model in /tmp to avoid read-only fs and bundle size limits
    MODEL_PATH = (DATA_DIR / 'trained_model.pkl') if IS_VERCEL else (BASE_DIR / 'trained_model.pkl')
    # Optional: remote model URL for cold-start download (set via env MODEL_URL)
    MODEL_URL = os.getenv('MODEL_URL')
    # Use enhanced dataset if available, fallback to original
    DATASET_PATH = BASE_DIR / 'automotive_mock_dataset_enhanced.csv' if (BASE_DIR / 'automotive_mock_dataset_enhanced.csv').exists() else BASE_DIR / 'automotive_mock_dataset.csv'
    
    # Server configuration
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'  # Default False for production
    
    # Security
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = (DATA_DIR / 'logs' / 'app.log')

    # Database path (SQLite). Must be writable; use /tmp on Vercel
    DB_PATH = (DATA_DIR / 'predictions.db')
    
    # API Configuration
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload size
    
    # Maintenance thresholds
    CRITICAL_RUL_THRESHOLD = 50  # hours
    WARNING_RUL_THRESHOLD = 200  # hours
    
    # RUL conversion (hours to kilometers)
    # Average operational speed for converting RUL hours to kilometers
    AVG_OPERATIONAL_SPEED_KMH = 40  # km/h (mixed usage: city + highway)
    
    # Vehicle categories with specific operational speeds and multipliers
    VEHICLE_CATEGORIES = {
        'passenger_car': {
            'name': 'Passenger Car',
            'avg_speed_kmh': 35,  # City/highway mix
            'rul_multiplier': 1.0,  # Base multiplier
            'description': 'Standard passenger vehicles'
        },
        'commercial_truck': {
            'name': 'Commercial Truck',
            'avg_speed_kmh': 25,  # Lower speed, heavy loads
            'rul_multiplier': 0.8,  # Higher wear rate
            'description': 'Heavy-duty commercial vehicles'
        },
        'delivery_van': {
            'name': 'Delivery Van',
            'avg_speed_kmh': 30,  # Stop-start city driving
            'rul_multiplier': 0.9,  # Moderate wear rate
            'description': 'Urban delivery vehicles'
        },
        'emergency_vehicle': {
            'name': 'Emergency Vehicle',
            'avg_speed_kmh': 45,  # Higher speeds, urgent operations
            'rul_multiplier': 1.2,  # Extended duty cycles
            'description': 'Police, ambulance, fire trucks'
        },
        'construction_vehicle': {
            'name': 'Construction Vehicle',
            'avg_speed_kmh': 15,  # Very low speed, harsh conditions
            'rul_multiplier': 0.6,  # High wear rate
            'description': 'Heavy machinery and construction equipment'
        }
    }

    # --- Real-time sensor value ranges per component & key sensor ---
    # NOTE: Sensor types and names must match the training dataset exactly
    # Ranges based on actual dataset values with reasonable safety margins
    SENSOR_RANGES = {
        'Engine Block': {
            'Pressure (PSI)': (200, 700),
            'Temp (°C)': (60, 120),
        },
        'Transmission': {
            'Pressure (PSI)': (50, 800),
            'Temp (°C)': (30, 150),
            'Vibration (Hz)': (1000, 10000),
        },
        'Brake System': {
            'Pressure (PSI)': (200, 1000),
            'Temp (°C)': (20, 200),
            'Wear (%)': (0, 100),
        },
        'Battery': {
            'Current (A)': (0, 500),
            'Voltage (V)': (9, 15),
            'Temp (°C)': (0, 60),
        },
        'Clutch System': {
            'Temp (°C)': (20, 130),
            'Vibration (Hz)': (0, 10000),
        },
        'Suspension': {
            'Load (kg)': (200, 2000),
            'Vibration (Hz)': (0, 10000),
        },
        'Fuel System': {
            'Pressure (PSI)': (100, 1200),
            'Flow (L/min)': (1, 15),
            'Temp (°C)': (20, 130),
        },
        'Alternator': {
            'Voltage (V)': (11, 16),
            'Temp (°C)': (50, 120),
            'Current (A)': (0, 200),
        },
        'Turbocharger': {
            'Speed (RPM)': (1000, 150000),
            'Pressure (PSI)': (50, 600),
            'Temp (°C)': (50, 500),
        },
        'Drive Belts': {
            'Temp (°C)': (30, 120),
            'Vibration (Hz)': (0, 10000),
        },
        'Steering System': {
            'Torque (Nm)': (0, 150),
            'Pressure (PSI)': (100, 1000),
        },
        'Starter': {
            'Voltage (V)': (9, 15),
            'Current (A)': (50, 500),
        },
        'ECU': {
            'Response Time (ms)': (0, 1000),
            'Error Codes': (0, 1),  # Binary: 0=No errors, 1=Errors present
        },
    }
    
    @staticmethod
    def ensure_logs_directory():
        """Ensure logs directory exists"""
        log_dir = Config.LOG_FILE.parent
        log_dir.mkdir(parents=True, exist_ok=True)

