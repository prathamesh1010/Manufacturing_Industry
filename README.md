# Predictive Maintenance System

A professional-grade Flask web application for predicting Remaining Useful Life (RUL) of automotive components using machine learning.

## Features

### Core Capabilities
- **AI-Powered Predictions**: Random Forest-based RUL predictions with high accuracy
- **Dual RUL Metrics**: Predictions in both hours and kilometers for better planning
- **Vehicle Categories**: Different vehicle types with category-specific calculations
  - Passenger Car, Commercial Truck, Delivery Van, Emergency Vehicle, Construction Vehicle
  - Each category has different operational speeds and wear patterns
  - More accurate predictions based on vehicle usage patterns
- **Confidence Intervals**: Every prediction includes confidence scores and ranges
- **Feature Importance**: See which factors most influence the prediction
- **Real-time Analysis**: Instant maintenance recommendations
- **Batch Processing**: Predict multiple components at once
- **Historical Tracking**: All predictions saved for analysis

### User Interface
- **Modern Web Interface**: Responsive Bootstrap 5 design
- **Auto-Simulation**: One-click sensor data generation for testing and demos
- **Interactive Results**: Dynamic visualization of prediction details
- **Confidence Indicators**: Visual badges showing prediction reliability
- **Feature Charts**: Progress bars showing top contributing factors
- **Professional Styling**: Gradient colors and smooth animations

### Enterprise Features
- **Comprehensive Logging**: Detailed logs for debugging and monitoring
- **Health Monitoring**: Built-in health check endpoint with metrics
- **Advanced Analytics Dashboard**: Comprehensive business intelligence
  - Performance metrics and KPI tracking
  - Vehicle category analysis and comparison
  - Failure prediction and risk assessment
  - Maintenance schedule optimization
  - Sensor correlation analysis
  - **Vehicle-centric analytics with filtering and drill-down**
- **Database Integration**: SQLite for persistent data storage
- **Production Ready**: Configurable via environment variables
- **Type Safety**: Full type hints for better code quality

## Project Structure

```
PdM/
├── app.py                      # Main Flask application
├── model_training.py           # Model training script
├── config.py                  # Configuration management
├── requirements.txt            # Python dependencies
├── trained_model.pkl          # Trained model (generated)
├── automotive_mock_dataset.csv # Training dataset
├── logs/                      # Application logs (auto-generated)
└── templates/
    └── index.html             # Web interface
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip

### Setup

1. Clone the repository:
```bash
cd PdM
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Train the model:
```bash
python model_training.py
```

## Running the Application

### Development Mode

```bash
python app.py
```

The application will be available at `http://localhost:5000`

### Production Mode

Using Gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Configuration

The application can be configured via environment variables or by editing `config.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server host |
| `PORT` | `5000` | Server port |
| `DEBUG` | `False` | Debug mode |
| `LOG_LEVEL` | `INFO` | Logging level |
| `AVG_OPERATIONAL_SPEED_KMH` | `40` | Average speed for converting RUL hours to km |

Example:
```bash
export HOST=0.0.0.0
export PORT=8080
export DEBUG=False
python app.py
```

## API Endpoints

### Web Interface
- `GET /` - Main web interface

### Prediction
- `POST /predict` - Predict RUL for component data
  - Form data: vehicle_id, vehicle_category, component, sensor_type, sensor_value, usage_mileage, ambient_temp, error_codes, failure_label
  - Returns: RUL, RUL_km, confidence, range, recommendation, feature importance

### Batch Processing
- `POST /batch_predict` - Predict RUL for multiple records
  - JSON: `{ "vehicle_category": "passenger_car", "records": [ { ... component data ... } ] }`
  - Returns: Array of prediction results with success status

### Vehicle Management
- `GET /api/vehicles` - Get list of all vehicles with status
- `GET /api/vehicle/<vehicle_id>` - Get detailed component information for specific vehicle
- `GET /api/vehicle-categories` - Get available vehicle categories and their configurations

### Analytics & Intelligence
- `GET /api/analytics/trends?days=30` - RUL trend analysis over time
- `GET /api/analytics/distribution` - Component distribution analysis
- `GET /api/analytics/health` - Health status analysis
- `GET /api/analytics/recommendations` - Smart maintenance recommendations
- `GET /api/analytics/cost` - Maintenance cost estimates
- `GET /api/analytics/performance-metrics?vehicle_id=V001` - KPI dashboard (fleet or vehicle-specific)
- `GET /api/analytics/vehicle-categories` - Vehicle category analysis
- `GET /api/analytics/failure-prediction` - Failure risk assessment
- `GET /api/analytics/maintenance-schedule` - Schedule optimization
- `GET /api/analytics/sensor-correlation?vehicle_id=V001` - Sensor correlation analysis (fleet or vehicle-specific)
- `GET /api/analytics/vehicle-summary` - All vehicles analytics summary
- `GET /api/analytics/vehicle/<vehicle_id>/components` - Detailed component analysis for specific vehicle

### Data Lookup
- `GET /get_components` - Get available components
- `GET /get_sensor_types` - Get available sensor types
- `GET /get_error_codes` - Get available error codes

### System
- `GET /health` - Health check endpoint (includes model metrics)
- `GET /train_model` - Train/re-train the model

## Usage Example

### Via Web Interface

1. Navigate to `http://localhost:5000`
2. Fill in the component information:
   - Select vehicle component
   - Choose sensor type
   - Enter sensor value
   - Enter usage mileage
   - Enter ambient temperature
   - Select error codes
   - Select failure status
3. Click "Predict RUL"
4. View the predicted RUL and maintenance recommendation

### Via API

#### Single Prediction
```bash
curl -X POST http://localhost:5000/predict \
  -F "component=Engine Block" \
  -F "sensor_type=Temp (°C)" \
  -F "sensor_value=85" \
  -F "usage_mileage=50000" \
  -F "ambient_temp=25" \
  -F "error_codes=None" \
  -F "failure_label=0"
```

#### Batch Prediction
```bash
curl -X POST http://localhost:5000/batch_predict \
  -H "Content-Type: application/json" \
  -d '{
    "records": [
      {
        "Component": "Engine Block",
        "Sensor_Type": "Temp (°C)",
        "Sensor_Value": 85,
        "Usage_Mileage": 50000,
        "Ambient_Temp": 25,
        "Error_Codes": "None",
        "Failure_Label": 0
      }
    ]
  }'
```

#### Get Statistics
```bash
curl http://localhost:5000/stats
```

#### Get Prediction History
```bash
curl "http://localhost:5000/history?limit=10"
```

## Response Format

### Single Prediction Response
```json
{
  "success": true,
  "predicted_rul": 245.67,
  "predicted_rul_km": 9826.8,
  "confidence": 0.85,
  "confidence_level": "HIGH",
  "min_rul": 36.85,
  "max_rul": 454.49,
  "min_rul_km": 1474.0,
  "max_rul_km": 18179.6,
  "recommendation": "NORMAL - Regular monitoring recommended",
  "alert_level": "success",
  "input_data": { ... },
  "timestamp": "2024-01-01T12:00:00",
  "processing_time": 0.045,
  "feature_importance": { ... }
}
```

## Model Architecture

The system uses a **Random Forest Regressor** with the following parameters:
- **n_estimators**: 100
- **max_depth**: 10
- **min_samples_split**: 5
- **min_samples_leaf**: 2

### Features
- Component type (categorical)
- Sensor type (categorical)
- Sensor value (numerical)
- Usage mileage (numerical)
- Ambient temperature (numerical)
- Error codes (categorical)
- Failure label (binary)

### Preprocessing
- Label encoding for categorical features
- Standard scaling for numerical features
- Handles missing values and unseen categories

## Maintenance Recommendations

The system provides three levels of recommendations:

- **CRITICAL** (< 50 hours RUL): Immediate maintenance required
- **WARNING** (50-200 hours RUL): Schedule maintenance soon
- **NORMAL** (> 200 hours RUL): Regular monitoring recommended

## Logging

Logs are written to both console and `logs/app.log`. Log levels include:
- DEBUG: Detailed diagnostic information
- INFO: General informative messages
- WARNING: Warning messages
- ERROR: Error messages

## Development

### Project Requirements

- Flask 2.3.3
- scikit-learn 1.3.0
- pandas 2.0.3
- numpy 1.24.3
- joblib 1.3.2
- gunicorn 21.2.0 (production)

### Testing the API

```bash
# Health check
curl http://localhost:5000/health

# Get components
curl http://localhost:5000/get_components

# Get sensor types
curl http://localhost:5000/get_sensor_types
```

## Troubleshooting

### Model Not Found
If you see "Model not loaded", train the model:
```bash
python model_training.py
```

### Port Already in Use
Change the port in `config.py` or set environment variable:
```bash
export PORT=8080
```

### Training Issues
Ensure the dataset file exists:
```bash
ls automotive_mock_dataset.csv
```

## License

This project is for educational purposes.

## Author

Predictive Maintenance Team

## Version

2.0.0 - Enhanced with confidence intervals, batch processing, and analytics

