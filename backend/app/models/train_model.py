"""
Professional ML Model Training Script
READS DATA FROM EXCEL/CSV FILE and trains the model
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, VotingRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
import joblib
import json
import os
import warnings
warnings.filterwarnings('ignore')

class FoodShelfLifeMLModel:
    """ML Model that learns from Excel/CSV dataset"""
    
    def __init__(self):
        self.model = None
        self.food_encoder = LabelEncoder()
        self.city_encoder = LabelEncoder()
        self.room_encoder = LabelEncoder()
        self.storage_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        self.model_metrics = {}
        
    def load_dataset(self, file_path):
        """Load dataset from Excel or CSV file"""
        print(f"\n📂 Loading dataset from: {file_path}")
        
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        else:
            raise ValueError("File must be .csv or .xlsx")
        
        print(f"✅ Loaded {len(df)} samples")
        print(f"📊 Columns: {list(df.columns)}")
        print(f"\n📋 First 5 rows:")
        print(df.head())
        
        return df
    
    def prepare_features(self, df):
        """Prepare features for ML training"""
        print("\n🔧 Preparing features for ML training...")
        
        # Encode categorical variables
        df['food_encoded'] = self.food_encoder.fit_transform(df['Food_Type'])
        df['city_encoded'] = self.city_encoder.fit_transform(df['City'])
        df['room_encoded'] = self.room_encoder.fit_transform(df['Room_Type'])
        df['storage_encoded'] = self.storage_encoder.fit_transform(df['Storage_Condition'])
        
        # Features for ML model
        features = ['food_encoded', 'city_encoded', 'room_encoded', 'storage_encoded', 'Temperature_C']
        X = df[features]
        y = df['Actual_Shelf_Life_Hours']
        
        # Scale temperature feature
        X['Temperature_C'] = self.scaler.fit_transform(X[['Temperature_C']])
        
        print(f"✅ Features shape: {X.shape}")
        print(f"✅ Target shape: {y.shape}")
        print(f"📊 Features used: {features}")
        
        return X, y
    
    def train(self, dataset_path):
        """Train ML model using dataset from Excel/CSV"""
        print("="*60)
        print("🤖 FRESHGUARD AI - ML MODEL TRAINING")
        print("="*60)
        
        # Load dataset
        df = self.load_dataset(dataset_path)
        
        # Prepare features
        X, y = self.prepare_features(df)
        
        # Split data
        print("\n📊 Splitting data into training and testing sets...")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        print(f"✅ Training set: {len(X_train)} samples")
        print(f"✅ Testing set: {len(X_test)} samples")
        
        # Initialize models
        print("\n🤖 Training ensemble models...")
        
        # Random Forest
        rf = RandomForestRegressor(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        
        # Gradient Boosting
        gb = GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        )
        
        # Train individual models
        print("   - Training Random Forest...")
        rf.fit(X_train, y_train)
        rf_pred = rf.predict(X_test)
        rf_r2 = r2_score(y_test, rf_pred)
        
        print("   - Training Gradient Boosting...")
        gb.fit(X_train, y_train)
        gb_pred = gb.predict(X_test)
        gb_r2 = r2_score(y_test, gb_pred)
        
        # Create ensemble
        print("   - Creating Ensemble Model...")
        self.model = VotingRegressor([
            ('random_forest', rf),
            ('gradient_boosting', gb)
        ])
        
        print("   - Training Ensemble...")
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test)
        
        self.model_metrics = {
            'random_forest_r2': float(rf_r2),
            'gradient_boosting_r2': float(gb_r2),
            'ensemble_r2': float(r2_score(y_test, y_pred)),
            'mae': float(mean_absolute_error(y_test, y_pred)),
            'rmse': float(np.sqrt(mean_squared_error(y_test, y_pred))),
            'accuracy_percent': float(r2_score(y_test, y_pred) * 100),
            'training_samples': len(X_train),
            'testing_samples': len(X_test),
            'total_samples': len(df)
        }
        
        # Cross validation
        print("\n📊 Performing Cross-Validation...")
        cv_scores = cross_val_score(self.model, X, y, cv=5)
        self.model_metrics['cv_mean'] = float(cv_scores.mean())
        self.model_metrics['cv_std'] = float(cv_scores.std())
        
        # Feature importance
        feature_importance = {
            'Food Type': float(rf.feature_importances_[0]),
            'City': float(rf.feature_importances_[1]),
            'Room Type': float(rf.feature_importances_[2]),
            'Storage Condition': float(rf.feature_importances_[3]),
            'Temperature': float(rf.feature_importances_[4])
        }
        self.model_metrics['feature_importance'] = feature_importance
        
        # Print results
        print("\n" + "="*60)
        print("📈 MODEL PERFORMANCE METRICS")
        print("="*60)
        print(f"🎯 Random Forest R²: {rf_r2:.4f}")
        print(f"🎯 Gradient Boosting R²: {gb_r2:.4f}")
        print(f"🏆 Ensemble R² Score: {self.model_metrics['ensemble_r2']:.4f}")
        print(f"📊 Accuracy: {self.model_metrics['accuracy_percent']:.2f}%")
        print(f"📉 Mean Absolute Error: {self.model_metrics['mae']:.2f} hours")
        print(f"📊 Root Mean Square Error: {self.model_metrics['rmse']:.2f} hours")
        print(f"🔄 Cross-Validation Score: {self.model_metrics['cv_mean']:.4f} (+/- {self.model_metrics['cv_std']:.4f})")
        
        print("\n⭐ FEATURE IMPORTANCE (What affects shelf life most):")
        for feature, importance in sorted(feature_importance.items(), key=lambda x: x[1], reverse=True):
            print(f"   {feature}: {importance:.2%}")
        
        return self.model_metrics
    
    def save_model(self):
        """Save trained model and encoders"""
        print("\n💾 Saving models...")
        
        # Create models directory
        os.makedirs('app/models', exist_ok=True)
        
        # Save model and encoders
        joblib.dump(self.model, 'app/models/shelf_life_model.pkl')
        joblib.dump(self.food_encoder, 'app/models/food_encoder.pkl')
        joblib.dump(self.city_encoder, 'app/models/city_encoder.pkl')
        joblib.dump(self.room_encoder, 'app/models/room_encoder.pkl')
        joblib.dump(self.storage_encoder, 'app/models/storage_encoder.pkl')
        joblib.dump(self.scaler, 'app/models/scaler.pkl')
        
        # Save metrics as JSON
        with open('app/models/model_metrics.json', 'w') as f:
            json.dump(self.model_metrics, f, indent=2)
        
        print("✅ Model saved successfully!")
        print("📁 Location: app/models/")
        print("   - shelf_life_model.pkl")
        print("   - food_encoder.pkl")
        print("   - city_encoder.pkl")
        print("   - room_encoder.pkl")
        print("   - storage_encoder.pkl")
        print("   - scaler.pkl")
        print("   - model_metrics.json")
    
    def predict(self, food_type, city, room_type, storage_condition, temperature):
        """Make a prediction using trained model"""
        # Encode inputs
        food_enc = self.food_encoder.transform([food_type])[0]
        city_enc = self.city_encoder.transform([city])[0]
        room_enc = self.room_encoder.transform([room_type])[0]
        storage_enc = self.storage_encoder.transform([storage_condition])[0]
        
        # Scale temperature
        temp_scaled = self.scaler.transform([[temperature]])[0][0]
        
        # Create feature array
        features = np.array([[food_enc, city_enc, room_enc, storage_enc, temp_scaled]])
        
        # Predict
        prediction = self.model.predict(features)[0]
        
        return max(1, int(prediction))

if __name__ == "__main__":
    print("="*60)
    print("🚀 FOOD SHELF LIFE ML MODEL TRAINING")
    print("="*60)
    
    # Path to your dataset
    # Change this to your actual file path
    DATASET_PATH = "data/food_dataset.csv"  # or .xlsx
    
    # Check if dataset exists
    if not os.path.exists(DATASET_PATH):
        print(f"\n⚠️ Dataset not found at: {DATASET_PATH}")
        print("\nPlease create the dataset file first!")
        print("\nExpected columns:")
        print("  - Food_Type")
        print("  - City")
        print("  - Room_Type")
        print("  - Storage_Condition")
        print("  - Temperature_C")
        print("  - Actual_Shelf_Life_Hours")
        exit(1)
    
    # Train model
    trainer = FoodShelfLifeMLModel()
    metrics = trainer.train(DATASET_PATH)
    trainer.save_model()
    
    # Test predictions
    print("\n" + "="*60)
    print("🔮 SAMPLE PREDICTIONS (Using trained model)")
    print("="*60)
    
    test_cases = [
        ("Milk", "Delhi", "Non-AC Room", "Room Temperature", 40),
        ("Milk", "Bangalore", "AC Room", "Room Temperature", 24),
        ("Chicken", "Delhi", "Non-AC Room", "Room Temperature", 40),
        ("Fish", "Mumbai", "Non-AC Room", "Room Temperature", 34),
        ("Cheese", "Bangalore", "AC Room", "Refrigerator", 4),
    ]
    
    for food, city, room, storage, temp in test_cases:
        try:
            hours = trainer.predict(food, city, room, storage, temp)
            print(f"📌 {food:10} | {city:10} | {room:12} | {temp:2}°C → {hours:3} hours")
        except Exception as e:
            print(f"❌ Error predicting {food}: {e}")
    
    print("\n" + "="*60)
    print("✅ ML MODEL TRAINING COMPLETE!")
    print("="*60)