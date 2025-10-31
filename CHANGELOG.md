# Changelog

## [2.6.0] - Vehicle-Centric Analytics Dashboard

### Added
- **Vehicle Analytics Summary**: Comprehensive vehicle overview at the top of analytics
  - Vehicle cards showing health status, RUL, component count, and category
  - Color-coded health indicators (Healthy/Warning/Critical)
  - Quick access to detailed vehicle analytics
  - Vehicle selector dropdown for filtering analytics

- **Vehicle-Specific Analytics**: Filter analytics by individual vehicles
  - Performance metrics filtered by vehicle
  - Sensor correlation analysis per vehicle
  - Component analysis for specific vehicles
  - Vehicle-specific maintenance recommendations

- **Enhanced Analytics API**: Vehicle filtering support
  - `/api/analytics/performance-metrics?vehicle_id=V001` - Vehicle-specific KPIs
  - `/api/analytics/sensor-correlation?vehicle_id=V001` - Vehicle sensor analysis
  - `/api/analytics/vehicle-summary` - All vehicles analytics summary
  - `/api/analytics/vehicle/<vehicle_id>/components` - Detailed component analysis

- **Interactive Vehicle Analytics**: Click-to-drill-down functionality
  - Click any vehicle card to view detailed analytics
  - Vehicle-specific performance metrics display
  - Component risk analysis per vehicle
  - Sensor correlation patterns per vehicle

### Enhanced
- **Analytics UI**: Vehicle-centric design
  - Vehicle selector dropdown with health status indicators
  - Vehicle analytics summary cards at the top
  - Filtered analytics based on selected vehicle
  - "View Detailed Analytics" buttons for each vehicle

- **Data Organization**: Analytics now organized by vehicles
  - Fleet-wide analytics when no vehicle selected
  - Individual vehicle analytics when vehicle selected
  - Comparative analysis across vehicles
  - Vehicle-specific insights and recommendations

### Technical Improvements
- **Vehicle Filtering**: All analytics methods support vehicle_id parameter
- **Dynamic UI Updates**: Analytics sections update based on vehicle selection
- **Performance Optimization**: Efficient vehicle-specific queries
- **Data Consistency**: Consistent vehicle-centric data across all analytics

## [2.5.0] - Enhanced Analytics Dashboard

### Added
- **Performance Metrics Dashboard**: Comprehensive KPI tracking
  - Total predictions, vehicles, and components count
  - Average RUL and health score calculations
  - Health distribution breakdown (excellent, good, fair, poor, critical)
  - Recent activity tracking (last 7 days)

- **Vehicle Category Analysis**: Category-specific performance insights
  - RUL patterns by vehicle category (passenger car, truck, van, etc.)
  - Count, average, min/max RUL per category
  - Comparative analysis across vehicle types

- **Failure Prediction Analysis**: Proactive failure identification
  - Components most likely to fail soon
  - Risk level classification (HIGH, MEDIUM, LOW)
  - Failure rate calculations per component
  - Critical component prioritization

- **Maintenance Schedule Optimization**: Intelligent scheduling recommendations
  - Urgent maintenance alerts (RUL < 200 hours)
  - Scheduled maintenance windows (RUL 200-400 hours)
  - Priority-based component ranking
  - Vehicle-specific maintenance planning

- **Sensor Correlation Analysis**: Data-driven insights
  - Correlation between sensor values and RUL
  - Component-specific sensor performance patterns
  - Sample size validation for statistical significance
  - Positive/negative/neutral correlation classification

### Enhanced
- **Analytics API Endpoints**: New comprehensive analytics endpoints
  - `/api/analytics/performance-metrics` - KPI dashboard data
  - `/api/analytics/vehicle-categories` - Category analysis
  - `/api/analytics/failure-prediction` - Failure risk analysis
  - `/api/analytics/maintenance-schedule` - Schedule optimization
  - `/api/analytics/sensor-correlation` - Sensor correlation analysis

- **Analytics UI**: Expanded dashboard with new sections
  - Performance metrics cards with color-coded indicators
  - Interactive tables for detailed analysis
  - Alert-based maintenance recommendations
  - Responsive design for all screen sizes

### Technical Improvements
- **Parallel Data Loading**: All analytics load simultaneously for better performance
- **Error Handling**: Robust error handling for all analytics endpoints
- **Data Validation**: Input validation and null handling
- **Performance Optimization**: Efficient SQL queries with proper indexing

## [2.4.0] - Vehicle Category System

### Added
- **Vehicle Category Configuration**: Different vehicle types with specific operational parameters
  - Passenger Car: 35 km/h, 1.0x multiplier (standard vehicles)
  - Commercial Truck: 25 km/h, 0.8x multiplier (heavy-duty, higher wear)
  - Delivery Van: 30 km/h, 0.9x multiplier (stop-start city driving)
  - Emergency Vehicle: 45 km/h, 1.2x multiplier (extended duty cycles)
  - Construction Vehicle: 15 km/h, 0.6x multiplier (harsh conditions, high wear)

- **Category-Specific RUL Calculations**: RUL predictions now vary by vehicle category
  - Different operational speeds affect km conversion
  - Category-specific multipliers adjust RUL based on usage patterns
  - More accurate predictions for different vehicle types

- **Vehicle Category Dropdown**: UI selection for vehicle category
  - Added to both single prediction and batch prediction forms
  - Clear descriptions of each category
  - Defaults to "Passenger Car" for backward compatibility

- **Enhanced Fleet Dashboard**: Vehicle category display
  - Shows vehicle category in fleet vehicle cards
  - Category information in vehicle details modal
  - Better organization of fleet by vehicle type

### Changed
- **Database Schema**: Added `vehicle_category` column to predictions table
  - Automatic migration for existing databases
  - Stores category for each prediction
  - Enables category-based analytics

- **API Endpoints**: Updated to handle vehicle categories
  - `/predict` endpoint accepts `vehicle_category` parameter
  - `/batch_predict` endpoint supports category for all records
  - New `/api/vehicle-categories` endpoint returns available categories
  - Updated `/api/vehicles` endpoint includes category information

- **RUL Calculation Logic**: Enhanced `_calculate_rul_km` method
  - Takes vehicle category as parameter
  - Applies category-specific speed and multiplier
  - Returns min/max RUL range for better accuracy

### Technical Details
- **Configuration**: Vehicle categories defined in `config.py`
- **Database Migration**: Automatic column addition on startup
- **UI Integration**: Category dropdown in prediction forms
- **Backward Compatibility**: Existing predictions default to "passenger_car"

## [2.3.0] - Vehicle-Based Fleet Management System

### Added
- **Vehicle ID Tracking**: All predictions now include vehicle_id field
  - Group components by vehicle (V001, V002, TRUCK-123, etc.)
  - Track multiple vehicles in fleet
  - Database column added with automatic migration

- **Revamped Fleet Dashboard**: Vehicle-centric view instead of component-centric
  - View all vehicles in fleet with status cards
  - Color-coded status (Healthy/Warning/Critical)
  - Vehicle stats: Total, Healthy, Warning, Critical counts
  - Click any vehicle to see all component details
  
- **Vehicle Detail Modal**: Complete component breakdown per vehicle
  - All 13 components for selected vehicle
  - RUL in both hours and kilometers for each component
  - Sensor values, mileage, and recommendations
  - Overall vehicle status based on minimum RUL

- **New API Endpoints**:
  - `GET /api/vehicles` - List all vehicles with fleet status
  - `GET /api/vehicle/<vehicle_id>` - Get detailed component data for specific vehicle

- **Vehicle Selector in Prediction Form**:
  - Input field for Vehicle ID on prediction page
  - Default value: V001
  - Helpful tips for consistent naming
  - All predictions automatically grouped by vehicle

### Improved
- Fleet management now scales to unlimited vehicles
- Better organization of component data
- Easier fleet-wide monitoring and maintenance planning
- Mobile-friendly vehicle cards and modal dialogs

### Database
- Added `vehicle_id TEXT` column to predictions table
- Automatic migration preserves existing data
- Old predictions assigned "Unknown" vehicle_id

## [2.2.0] - Auto-Simulation Feature

### Added
- **Sensor Data Auto-Simulation**: Automatically fill forms with realistic random sensor data
  - "Auto-Fill (Simulate)" button on single prediction page
  - "Auto-Fill All" button on multi-component dashboard  
  - Realistic value ranges for each sensor type (Temperature, Pressure, Voltage, etc.)
  - Random mileage generation (10,000 - 200,000 miles)
  - Random ambient temperature (-10°C to 45°C)
  - Visual feedback with green borders and success notifications
  - "Clear All" button to reset all fields
  - Perfect for testing and demonstrations

### User Experience
- Toast notifications for user feedback
- Animated field highlights when auto-filled
- One-click demo data generation

## [2.1.0] - RUL in Kilometers Feature

### Added
- **RUL in Kilometers**: Predictions now include Remaining Useful Life in both hours and kilometers
  - Configurable conversion rate (default: 40 km/h operational speed)
  - Display in all UI components (single predictions, batch analysis, maintenance scheduler)
  - Included in API responses with `predicted_rul_km`, `min_rul_km`, and `max_rul_km` fields
  - Database schema updated to store RUL in km
  - Automatic migration for existing databases

### Configuration
- New config parameter `AVG_OPERATIONAL_SPEED_KMH` for customizing hour-to-km conversion

## [2.0.0] - Enhanced Version with Advanced Features

### Added

#### Model Enhancements
- **Confidence Intervals**: Predictions now include confidence scores and ranges
- **Feature Importance**: Display of top contributing features for each prediction
- **Model Metrics**: Training metrics (MAE, R², RMSE) are stored and accessible
- **Improved Accuracy**: Better handling of edge cases and unseen data

#### New API Endpoints
- `GET /history` - Retrieve prediction history
- `POST /batch_predict` - Process multiple predictions at once
- `GET /stats` - Get statistical analytics and insights
- Enhanced `GET /health` - Now includes model metrics

#### Database Integration
- SQLite database for storing prediction history
- Automatic tracking of all predictions
- Historical data analysis

#### User Interface
- Confidence level indicators (HIGH/MEDIUM/LOW)
- Prediction ranges displayed
- Feature importance visualization with progress bars
- Enhanced result display with statistics

#### Analytics Features
- Prediction statistics (average, min, max, median RUL)
- Confidence level tracking
- Component-wise analysis
- Recommendation frequency tracking

### Improved

- Better error handling and logging
- More comprehensive input validation
- Enhanced documentation
- Production-ready configuration
- Better code organization with type hints

### Technical Details

- Confidence calculation using Random Forest tree variance
- Database schema for tracking predictions
- Batch processing capability
- Statistical analysis of prediction patterns

## [1.0.0] - Initial Release

### Features
- Basic RUL prediction
- Simple web interface
- Component and sensor selection
- Maintenance recommendations based on RUL thresholds

