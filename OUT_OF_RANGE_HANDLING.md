# Out-of-Range Input Handling

## Overview

The prediction system now **accepts any sensor input values**, including those outside the normal operating ranges. This allows for accurate predictions even when components are operating in abnormal or extreme conditions.

## Previous Behavior

**❌ Old System:**
- Sensor values outside the defined ranges were **clamped** to the min/max
- Input `400` for a range of `200-700` became `700` if input was `800`
- Input values were artificially modified before prediction
- Could not test failure scenarios or extreme conditions
- Predictions based on modified, not actual, input values

## New Behavior

**✅ Current System:**
- All sensor values are **accepted as-is**
- No clamping or modification of input values
- Out-of-range values are **logged** (info level) for awareness
- Predictions use **actual input values**
- System can handle:
  - Critical conditions (extreme high/low values)
  - Component failures
  - Sensor malfunctions
  - Emergency scenarios

## Technical Changes

### Modified Function: `clamp_sensor_value()`

**Before:**
```python
def clamp_sensor_value(component, sensor_type, value):
    # ... find range ...
    clamped = max(minval, min(maxval, value))  # FORCED clamping
    if clamped != original:
        logger.warning(f"Clamped value: {original} -> {clamped}")
        return clamped, True, minval, maxval
    # ...
```

**After:**
```python
def clamp_sensor_value(component, sensor_type, value):
    # ... find range ...
    if original < minval or original > maxval:
        logger.info(f"Out-of-range value: {original} (expected: {minval}-{maxval}). Using as-is.")
        return original, True, minval, maxval  # RETURN ORIGINAL, NOT CLAMPED
    # ...
```

### Response Format

**Before:**
```json
{
  "success": true,
  "predicted_rul": 150,
  "clamped_fields": {
    "Sensor_Value": {
      "new": 700,
      "original": 800,
      "range": [200, 700]
    }
  }
}
```

**After:**
```json
{
  "success": true,
  "predicted_rul": 45,
  "out_of_range_fields": {
    "Sensor_Value": {
      "value": 800,
      "range": [200, 700]
    }
  }
}
```

## Use Cases

### 1. Testing Component Failures
```python
# Simulate brake failure with extremely high wear
Brake System, Wear (%), 95, ...  # 95% wear (max is usually ~80%)
# Result: Low RUL prediction (appropriate for failure condition)
```

### 2. Extreme Environmental Conditions
```python
# Test in extreme cold
Component, Temp (°C), -30, ...  # Very cold (normal: 20-30°C)
# Result: Model predicts based on actual cold conditions
```

### 3. Sensor Malfunction Detection
```python
# Detect when sensor readings are impossible
Battery, Voltage (V), 25, ...  # 25V is impossible (max: 15V)
# Result: System accepts value but may predict unusual RUL
```

### 4. Emergency Scenarios
```python
# High-pressure emergency situation
Engine Block, Pressure (PSI), 900, ...  # Very high pressure (max: 700)
# Result: Critical RUL prediction based on actual dangerous condition
```

## Examples

### Example 1: Normal Operation
**Input:**
```
Component: Engine Block
Sensor: Pressure (PSI)
Value: 450 (within 200-700 range)
```
**Behavior:**
- ✅ Accepted
- ✅ No warnings
- ✅ Prediction based on normal operation

### Example 2: Low Pressure (Critical)
**Input:**
```
Component: Engine Block
Sensor: Pressure (PSI)
Value: 150 (below 200-700 range)
```
**Behavior:**
- ✅ Accepted
- ℹ️ Info logged: "Out-of-range value: 150 (expected: 200-700). Using as-is."
- ✅ Prediction reflects low pressure condition (likely low RUL)

### Example 3: High Pressure (Emergency)
**Input:**
```
Component: Engine Block
Sensor: Pressure (PSI)
Value: 800 (above 200-700 range)
```
**Behavior:**
- ✅ Accepted
- ℹ️ Info logged: "Out-of-range value: 800 (expected: 200-700). Using as-is."
- ✅ Prediction reflects high pressure condition (likely critical RUL)

## Range Definitions

Ranges are defined in `config.py` for guidance and validation, but are **not enforced**:

```python
SENSOR_RANGES = {
    'Engine Block': {
        'Pressure (PSI)': (200, 700),  # Guidance only
        'Temp (°C)': (60, 120),
    },
    # ... more components
}
```

**Purpose of Ranges:**
- Guide users on expected values
- Help with input validation UI
- Provide context for logging
- Not used to restrict predictions

## Benefits

### ✅ Advantages

1. **Realistic Predictions**
   - Based on actual sensor readings
   - No artificial modifications
   - Accurate for all conditions

2. **Failure Testing**
   - Can simulate critical conditions
   - Test emergency scenarios
   - Validate alert systems

3. **Sensor Flexibility**
   - Handle sensor malfunctions
   - Accept all valid inputs
   - No restrictions

4. **Better Diagnostics**
   - Predictions reflect true conditions
   - Can identify out-of-spec components
   - More accurate health assessments

### ⚠️ Considerations

1. **Model Boundaries**
   - Model trained on specific ranges
   - Very extreme values may have lower confidence
   - Predictions for extreme outliers may be less accurate

2. **Data Quality**
   - Users should verify extreme values
   - May indicate sensor malfunction
   - System assumes inputs are valid

3. **Logging**
   - Out-of-range values are logged
   - Monitor logs for unusual patterns
   - Can indicate systemic issues

## Logging

### Log Levels

**Before (Warning):**
```
WARNING: Clamped value for Engine Block/Pressure (PSI): 800 -> 700 (allowed: 200-700)
```

**After (Info):**
```
INFO: Out-of-range value for Engine Block/Pressure (PSI): 800 (expected: 200-700). Using as-is for prediction.
```

### Monitoring

Log patterns can help identify:
- Consistent out-of-range readings (sensor calibration issues)
- Emergency conditions (all vehicles showing extreme values)
- Data quality problems (invalid sensor data)

## Testing

### Test Case 1: Normal Operation
```python
Component: Battery
Sensor: Voltage (V)
Value: 12.5  # Within 9-15V range
Expected: No warnings, normal RUL prediction
```

### Test Case 2: Low Critical
```python
Component: Battery
Sensor: Voltage (V)
Value: 8.0  # Below 9-15V range
Expected: Warning logged, low RUL prediction (critical)
```

### Test Case 3: High Critical
```python
Component: Battery
Sensor: Voltage (V)
Value: 16.0  # Above 9-15V range
Expected: Warning logged, low RUL prediction (overvoltage)
```

## API Behavior

### Single Prediction (`/predict`)

**Request:**
```json
{
  "component": "Engine Block",
  "sensor_type": "Pressure (PSI)",
  "sensor_value": 800,  // Out of range
  ...
}
```

**Response:**
```json
{
  "success": true,
  "predicted_rul": 45,
  "out_of_range_fields": {
    "Sensor_Value": {
      "value": 800,
      "range": [200, 700]
    }
  }
}
```

### Batch Prediction (`/batch_predict`)

Similar behavior across all records:
- Each out-of-range value is logged
- Predictions use actual values
- Response includes `out_of_range_fields` per record

## Configuration

No configuration changes required. The system automatically accepts all values while still logging when they're outside expected ranges.

## Migration Notes

**Breaking Changes:**
- Response field changed from `clamped_fields` to `out_of_range_fields`
- No longer includes "new" vs "original" comparison
- Only includes value and range for out-of-range fields

**Compatibility:**
- Old client code expecting `clamped_fields` will need updates
- New clients should check `out_of_range_fields`
- Both indicate non-standard input values

---

**Summary:** The system now accepts and accurately predicts with **any sensor input values**, enabling realistic failure testing and emergency scenario validation while maintaining accurate predictions based on actual conditions.

