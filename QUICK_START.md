# Quick Start Guide - Predictive Maintenance System

## ⚡ Get Started in 3 Steps

### Step 1: Create Logs Directory
```bash
mkdir logs
```

### Step 2: Start the Application
```bash
python app.py
```

### Step 3: Open in Browser
```
http://localhost:5000
```

## 🎯 Try It Now!

1. **Open the browser** to http://localhost:5000
2. **Fill in the form** with any component data
3. **Click "Predict RUL"**
4. **See the results** with:
   - Predicted RUL
   - Confidence score
   - Min/Max range
   - Feature importance
   - Recommendation

## 📊 What You'll See

### Results Include:
- ✅ **Predicted RUL** (e.g., 245.67 hours)
- ✅ **Confidence Level** (HIGH/MEDIUM/LOW with color badge)
- ✅ **Confidence Percentage** (e.g., 85%)
- ✅ **Range** (e.g., 37 - 454 hours)
- ✅ **Top 5 Features** with progress bars
- ✅ **Recommendation** with alert color
- ✅ **Input Summary** for reference

## 🔍 Test the API

### Health Check:
```bash
curl http://localhost:5000/health
```

### Get Statistics:
```bash
curl http://localhost:5000/stats
```

### Get History:
```bash
curl http://localhost:5000/history?limit=10
```

### Component Health Score:
```bash
curl "http://localhost:5000/health_score/Engine%20Block"
```

## 💡 Tips

1. **No Failure Status Field** - Removed for simplicity
2. **All Fields Required** - Fill in all 6 fields
3. **Confidence Matters** - Higher confidence = more reliable
4. **Check Feature Importance** - See what matters most
5. **View History** - All predictions are saved

## 🎨 Visual Features

- **Color Coding**: Green = Healthy, Yellow = Warning, Red = Critical
- **Progress Bars**: Visual feature importance
- **Responsive Design**: Works on mobile and desktop
- **Smooth Animations**: Professional feel
- **Real-time Updates**: Instant results

## 🚀 What's Different?

### Before:
- Basic prediction
- No confidence info
- No feature insights
- No history tracking

### Now:
- ✅ Confidence intervals
- ✅ Feature importance
- ✅ Health scores
- ✅ Historical tracking
- ✅ Batch processing
- ✅ Analytics

**Start making meaningful predictions now!**

