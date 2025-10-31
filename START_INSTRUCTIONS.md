# How to Start the Predictive Maintenance System

## Prerequisites

1. Python 3.8 or higher installed
2. All dependencies installed (run `pip install -r requirements.txt`)

## Starting the Application

### Important: Create logs directory first

Before running the app, create the logs directory:

**Windows:**
```cmd
mkdir logs
```

**Linux/Mac:**
```bash
mkdir logs
```

### Run the Application

```bash
python app.py
```

### Access the Application

Once started, you'll see output like:
```
============================================================
Predictive Maintenance System
Status: Ready
Server: http://0.0.0.0:5000
============================================================
 * Running on http://127.0.0.1:5000
```

Open your browser and go to:
- http://localhost:5000

## Troubleshooting

### Error: `FileNotFoundError: logs\app.log`

**Solution:** Create the logs directory manually:
```cmd
mkdir logs
```

### Error: `Model not loaded`

**Solution:** Train the model first:
```bash
python model_training.py
```

Or visit: http://localhost:5000/train_model

### Port 5000 already in use

**Solution:** Change the port in `config.py` or set environment variable:
```bash
set PORT=8080
python app.py
```

## Application Status

To check if the application is running:

```bash
curl http://localhost:5000/health
```

Should return:
```json
{"model_loaded":true,"status":"healthy"}
```

## Next Steps

1. Open http://localhost:5000 in your browser
2. Fill in the component information
3. Click "Predict RUL"
4. View the results with confidence intervals and feature importance

