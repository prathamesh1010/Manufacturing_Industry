import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import warnings
warnings.filterwarnings('ignore')

class PredictiveMaintenanceModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_columns = []
        
    def load_and_preprocess_data(self, file_path):
        """Load and preprocess the dataset"""
        df = pd.read_csv(file_path)
        
        # Create a copy for preprocessing
        data = df.copy()
        
        print("Original data types:")
        print(data.dtypes)
        print(f"\nDataset shape: {data.shape}")
        
        # Check for missing values
        print(f"\nMissing values:")
        print(data.isnull().sum())
        
        # Convert Sensor_Value to numeric, handling errors
        print(f"\nConverting Sensor_Value to numeric...")
        data['Sensor_Value'] = pd.to_numeric(data['Sensor_Value'], errors='coerce')
        
        # Check for any non-numeric values that couldn't be converted
        nan_sensor_count = data['Sensor_Value'].isna().sum()
        if nan_sensor_count > 0:
            print(f"Warning: {nan_sensor_count} non-numeric Sensor_Values found and converted to NaN")
            # Fill NaN values with median
            sensor_median = data['Sensor_Value'].median()
            data['Sensor_Value'] = data['Sensor_Value'].fillna(sensor_median)
            print(f"Filled {nan_sensor_count} NaN values with median: {sensor_median}")
        
        print(f"\nData types after conversion:")
        print(data.dtypes)
        
        # Handle other missing values
        data['Error_Codes'] = data['Error_Codes'].fillna('Unknown')
        
        # Encode categorical variables
        categorical_columns = ['Component', 'Sensor_Type', 'Error_Codes']
        for col in categorical_columns:
            self.label_encoders[col] = LabelEncoder()
            data[col] = self.label_encoders[col].fit_transform(data[col].astype(str))
            print(f"Encoded {col}: {len(self.label_encoders[col].classes_)} unique values")
        
        # Define features and target
        feature_columns = ['Component', 'Sensor_Type', 'Sensor_Value', 'Usage_Mileage', 
                          'Ambient_Temp', 'Error_Codes', 'Failure_Label']
        
        self.feature_columns = feature_columns
        X = data[feature_columns]
        y = data['RUL (hours)']
        
        print(f"\nFinal features shape: {X.shape}")
        print(f"Target shape: {y.shape}")
        print(f"Feature ranges:")
        for col in feature_columns:
            if col in ['Sensor_Value', 'Usage_Mileage', 'Ambient_Temp']:
                print(f"  {col}: {X[col].min():.2f} to {X[col].max():.2f}")
        
        return X, y
    
    def train_model(self, X, y):
        """Train the Random Forest model"""
        # Split the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        print(f"\nTraining set: {X_train.shape}")
        print(f"Test set: {X_test.shape}")
        
        # Scale only numerical features
        numerical_features = ['Sensor_Value', 'Usage_Mileage', 'Ambient_Temp']
        
        print(f"Scaling numerical features: {numerical_features}")
        
        # Ensure all numerical features are actually numeric
        for col in numerical_features:
            X_train[col] = pd.to_numeric(X_train[col], errors='coerce')
            X_test[col] = pd.to_numeric(X_test[col], errors='coerce')
        
        # Fill any remaining NaN values with median
        for col in numerical_features:
            train_median = X_train[col].median()
            test_median = X_test[col].median()
            X_train[col] = X_train[col].fillna(train_median)
            X_test[col] = X_test[col].fillna(test_median)
        
        # Scale numerical features
        X_train_numerical = self.scaler.fit_transform(X_train[numerical_features])
        X_test_numerical = self.scaler.transform(X_test[numerical_features])
        
        # Convert back to DataFrame
        X_train_scaled = X_train.copy()
        X_test_scaled = X_test.copy()
        
        for i, col in enumerate(numerical_features):
            X_train_scaled[col] = X_train_numerical[:, i]
            X_test_scaled[col] = X_test_numerical[:, i]
        
        # Train Random Forest model with improved hyperparameters
        print("Training Random Forest model with optimized hyperparameters...")
        self.model = RandomForestRegressor(
            n_estimators=200,       # Increased from 100
            max_depth=20,           # Increased from 10 for more complex patterns
            min_samples_split=2,    # Reduced from 5 for more granular splits
            min_samples_leaf=1,     # Reduced from 2 for more flexibility
            max_features='sqrt',    # Use sqrt of features for better generalization
            bootstrap=True,
            oob_score=True,         # Out-of-bag score for validation
            random_state=42,
            n_jobs=-1,              # Use all available cores
            verbose=1               # Show training progress
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        # Make predictions
        y_pred = self.model.predict(X_test_scaled)
        
        # Calculate metrics
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # Calculate additional metrics
        mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100  # Mean Absolute Percentage Error
        
        print(f"\n=== MODEL TRAINING COMPLETE ===")
        print(f"Mean Absolute Error (MAE): {mae:.2f} hours")
        print(f"R² Score: {r2:.4f}")
        print(f"Mean Absolute Percentage Error (MAPE): {mape:.2f}%")
        if hasattr(self.model, 'oob_score_'):
            print(f"Out-of-Bag Score: {self.model.oob_score_:.4f}")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': self.feature_columns,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print(f"\nFeature Importance:")
        for _, row in feature_importance.iterrows():
            print(f"  {row['feature']}: {row['importance']:.4f}")
        
        # Sample predictions
        print(f"\nSample predictions from test set:")
        for i in range(min(3, len(y_test))):
            print(f"  Actual: {y_test.iloc[i]:.0f} hours, Predicted: {y_pred[i]:.0f} hours")
        
        return X_test_scaled, y_test, y_pred
    
    def predict(self, input_data):
        """Predict RUL for single input"""
        try:
            # Create a DataFrame with the input data
            input_df = pd.DataFrame([input_data])
            
            # Convert numerical fields
            input_df['Sensor_Value'] = pd.to_numeric(input_df['Sensor_Value'], errors='coerce')
            input_df['Usage_Mileage'] = pd.to_numeric(input_df['Usage_Mileage'], errors='coerce')
            input_df['Ambient_Temp'] = pd.to_numeric(input_df['Ambient_Temp'], errors='coerce')
            
            # Encode categorical variables
            for col in ['Component', 'Sensor_Type', 'Error_Codes']:
                if col in input_df.columns:
                    le = self.label_encoders[col]
                    # Handle unseen labels
                    if input_data[col] in le.classes_:
                        input_df[col] = le.transform([input_data[col]])[0]
                    else:
                        # Use the first class as default for unseen labels
                        input_df[col] = 0
            
            # Ensure all feature columns are present
            for col in self.feature_columns:
                if col not in input_df.columns:
                    input_df[col] = 0
            
            # Reorder columns to match training data
            input_df = input_df[self.feature_columns]
            
            # Scale numerical features
            numerical_features = ['Sensor_Value', 'Usage_Mileage', 'Ambient_Temp']
            
            # Ensure numerical features are numeric
            for col in numerical_features:
                input_df[col] = pd.to_numeric(input_df[col], errors='coerce')
                if input_df[col].isna().any():
                    # Fill with median from training
                    input_df[col] = input_df[col].fillna(0)
            
            input_numerical = self.scaler.transform(input_df[numerical_features])
            
            for i, col in enumerate(numerical_features):
                input_df[col] = input_numerical[:, i]
            
            # Make prediction
            prediction = self.model.predict(input_df)[0]
            
            return max(0, round(prediction, 2))  # Ensure non-negative RUL
            
        except Exception as e:
            print(f"Prediction error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def save_model(self, file_path, metrics=None):
        """Save the trained model and preprocessors"""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_columns': self.feature_columns,
            'metrics': metrics or {}
        }
        joblib.dump(model_data, file_path)
        print(f"\nModel saved to {file_path}")
    
    def load_model(self, file_path):
        """Load the trained model and preprocessors"""
        model_data = joblib.load(file_path)
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_columns = model_data['feature_columns']
        print(f"Model loaded from {file_path}")

def main():
    print("=== Predictive Maintenance Model Training ===")
    
    # Initialize and train the model
    pm_model = PredictiveMaintenanceModel()
    
    # Load and preprocess data
    print("\n1. Loading and preprocessing data...")
    # Try to use enhanced dataset first, fallback to original if not available
    import os
    if os.path.exists('automotive_mock_dataset_enhanced.csv'):
        print("   Using enhanced dataset for better accuracy...")
        X, y = pm_model.load_and_preprocess_data('automotive_mock_dataset_enhanced.csv')
    else:
        print("   Using original dataset...")
        X, y = pm_model.load_and_preprocess_data('automotive_mock_dataset.csv')
    
    # Train model
    print("\n2. Training model...")
    X_test, y_test, y_pred = pm_model.train_model(X, y)
    
    # Calculate metrics
    from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
    import numpy as np
    
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
    
    metrics = {
        'mean_absolute_error': mae,
        'r2_score': r2,
        'rmse': rmse,
        'mape': mape
    }
    
    if hasattr(pm_model.model, 'oob_score_'):
        metrics['oob_score'] = pm_model.model.oob_score_
    
    # Save model with metrics
    print("\n3. Saving model...")
    pm_model.save_model('trained_model.pkl', metrics=metrics)
    
    # Test prediction with sample data
    print("\n4. Testing prediction with sample data...")
    sample_data = {
        'Component': 'Engine Block',
        'Sensor_Type': 'Pressure (PSI)',
        'Sensor_Value': 500.0,
        'Usage_Mileage': 100000,
        'Ambient_Temp': 25,
        'Error_Codes': 'P0562',
        'Failure_Label': 0
    }
    
    # Test prediction function
    pm_model.load_model('trained_model.pkl')
    prediction = pm_model.predict(sample_data)
    print(f"\nSample Prediction Test:")
    print(f"Input: {sample_data}")
    print(f"Predicted RUL: {prediction:.2f} hours")
    
    print("\n=== Training completed successfully! ===")

if __name__ == "__main__":
    main()