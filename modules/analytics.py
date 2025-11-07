"""Analytics Module"""
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import sqlite3
import logging
from config import Config

logger = logging.getLogger(__name__)

analytics_bp = Blueprint('analytics', __name__)


class Analytics:
    def __init__(self, db_path):
        self.db_path = db_path
    
    def get_trends(self, days=30):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            since = (datetime.now() - timedelta(days=days)).isoformat()
            cursor.execute('''SELECT DATE(timestamp) as date, AVG(predicted_rul), COUNT(*)
                FROM predictions WHERE timestamp >= ? GROUP BY DATE(timestamp) ORDER BY date''',
                (since,))
            rows = cursor.fetchall()
            conn.close()
            
            dates = [str(d) for d, _, _ in rows]
            avg_ruls = [round(a or 0, 1) for _, a, _ in rows]
            
            trend = 'stable'
            if len(avg_ruls) >= 7:
                tail_avg = sum(avg_ruls[-7:]) / 7
                head_avg = sum(avg_ruls[:7]) / 7
                diff = tail_avg - head_avg
                if diff > 20: trend = 'improving'
                elif diff < -20: trend = 'declining'
            
            return {'dates': dates, 'avg_ruls': avg_ruls, 'trend': trend}
        except Exception as e:
            logger.error(f"Error: {e}")
            return {'dates': [], 'avg_ruls': [], 'trend': 'stable'}
    
    def get_component_distribution(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT component, COUNT(*) as count, AVG(predicted_rul) as avg_rul, AVG(predicted_rul_km) as avg_rul_km
                FROM predictions GROUP BY component ORDER BY count DESC LIMIT 10''')
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {'component': c, 'count': cnt, 'avg_rul': round(ar or 0, 1),
                 'avg_rul_km': round(km or (ar or 0) * 40, 1)}
                for c, cnt, ar, km in rows
            ]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_health_analysis(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT 
                CASE 
                    WHEN predicted_rul >= 400 THEN 'excellent'
                    WHEN predicted_rul >= 300 THEN 'good'
                    WHEN predicted_rul >= 200 THEN 'fair'
                    WHEN predicted_rul >= 100 THEN 'poor'
                    ELSE 'critical'
                END as health_status,
                COUNT(*) as count
                FROM predictions
                GROUP BY health_status''')
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {'status': status, 'count': cnt}
                for status, cnt in rows
            ]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_recommendations(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get critical components
            cursor.execute('''SELECT component, AVG(predicted_rul) as avg_rul, COUNT(*) as count
                FROM predictions 
                WHERE predicted_rul < 150 
                GROUP BY component 
                HAVING avg_rul < 150 
                ORDER BY avg_rul 
                LIMIT 5''')
            critical = cursor.fetchall()
            
            # Get overall stats
            cursor.execute('''SELECT AVG(predicted_rul), COUNT(*), MIN(predicted_rul) FROM predictions''')
            avg_rul, total_count, min_rul = cursor.fetchone()
            
            recommendations = []
            
            if avg_rul and avg_rul < 300:
                avg_rul_km = avg_rul * 40
                recommendations.append({
                    'type': 'warning',
                    'title': 'Fleet Health Alert',
                    'message': f'Average RUL is {avg_rul:.0f}h ({avg_rul_km:.0f}km). Consider preventive maintenance.',
                    'priority': 'high'
                })
            
            if critical:
                recommendations.append({
                    'type': 'danger',
                    'title': 'Critical Components Detected',
                    'message': f'{len(critical)} components need immediate attention',
                    'priority': 'high'
                })
            
            if min_rul and min_rul < 50:
                min_rul_km = min_rul * 40
                recommendations.append({
                    'type': 'danger',
                    'title': 'Urgent Maintenance Required',
                    'message': f'Component with RUL {min_rul:.0f}h ({min_rul_km:.0f}km) detected',
                    'priority': 'critical'
                })
            
            if not recommendations:
                recommendations.append({
                    'type': 'success',
                    'title': 'System Operating Normally',
                    'message': 'All components are in good health',
                    'priority': 'low'
                })
            
            conn.close()
            return recommendations
            
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_cost_estimate(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Count components by RUL ranges (SQLite compatible syntax)
            cursor.execute('''SELECT 
                SUM(CASE WHEN predicted_rul < 100 THEN 1 ELSE 0 END) as critical_count,
                SUM(CASE WHEN predicted_rul >= 100 AND predicted_rul < 200 THEN 1 ELSE 0 END) as high_count,
                SUM(CASE WHEN predicted_rul >= 200 AND predicted_rul < 300 THEN 1 ELSE 0 END) as medium_count,
                SUM(CASE WHEN predicted_rul >= 300 THEN 1 ELSE 0 END) as low_count
                FROM predictions''')
            row = cursor.fetchone()
            conn.close()
            
            critical_count, high_count, medium_count, low_count = row
            
            # Calculate costs
            critical_c = (critical_count or 0) * 5000
            high_c = (high_count or 0) * 2000
            medium_c = (medium_count or 0) * 1000
            low_c = (low_count or 0) * 500
            total_cost = critical_c + high_c + medium_c + low_c
            
            return {
                'critical': critical_c,
                'high': high_c,
                'medium': medium_c,
                'low': low_c,
                'total': total_cost
            }
        except Exception as e:
            logger.error(f"Error: {e}")
            return {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'total': 0}
    
    def get_vehicle_category_analysis(self):
        """Analyze RUL patterns by vehicle category"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT 
                vehicle_category,
                COUNT(*) as count,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul
                FROM predictions 
                WHERE vehicle_category IS NOT NULL 
                GROUP BY vehicle_category 
                ORDER BY avg_rul DESC''')
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'category': cat or 'Unknown',
                    'count': cnt,
                    'avg_rul': round(avg_rul or 0, 1),
                    'avg_rul_km': round(avg_rul_km or 0, 1),
                    'min_rul': round(min_rul or 0, 1),
                    'max_rul': round(max_rul or 0, 1)
                }
                for cat, cnt, avg_rul, avg_rul_km, min_rul, max_rul in rows
            ]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_failure_prediction_analysis(self):
        """Analyze components most likely to fail soon"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT 
                component,
                COUNT(*) as total_predictions,
                SUM(CASE WHEN predicted_rul < 100 THEN 1 ELSE 0 END) as critical_count,
                AVG(predicted_rul) as avg_rul,
                MIN(predicted_rul) as min_rul
                FROM predictions 
                GROUP BY component 
                HAVING critical_count > 0 OR avg_rul < 200
                ORDER BY critical_count DESC, avg_rul ASC
                LIMIT 10''')
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'component': comp,
                    'total_predictions': total,
                    'critical_count': critical,
                    'failure_rate': round((critical / total) * 100, 1) if total > 0 else 0,
                    'avg_rul': round(avg_rul or 0, 1),
                    'min_rul': round(min_rul or 0, 1),
                    'risk_level': 'HIGH' if critical > 0 or avg_rul < 100 else 'MEDIUM' if avg_rul < 200 else 'LOW'
                }
                for comp, total, critical, avg_rul, min_rul in rows
            ]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_maintenance_schedule_optimization(self):
        """Suggest optimal maintenance scheduling based on RUL patterns"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get components that need maintenance soon
            cursor.execute('''SELECT 
                component,
                vehicle_id,
                predicted_rul,
                predicted_rul_km,
                timestamp
                FROM predictions 
                WHERE predicted_rul < 200 
                ORDER BY predicted_rul ASC
                LIMIT 20''')
            urgent_components = cursor.fetchall()
            
            # Get maintenance windows (components with RUL 200-400)
            cursor.execute('''SELECT 
                component,
                vehicle_id,
                predicted_rul,
                predicted_rul_km,
                timestamp
                FROM predictions 
                WHERE predicted_rul BETWEEN 200 AND 400 
                ORDER BY predicted_rul ASC
                LIMIT 15''')
            scheduled_components = cursor.fetchall()
            
            conn.close()
            
            return {
                'urgent': [
                    {
                        'component': comp,
                        'vehicle_id': vehicle_id or 'Unknown',
                        'rul_hours': round(rul, 1),
                        'rul_km': round(rul_km or 0, 1),
                        'prediction_date': timestamp,
                        'priority': 'CRITICAL' if rul < 100 else 'HIGH'
                    }
                    for comp, vehicle_id, rul, rul_km, timestamp in urgent_components
                ],
                'scheduled': [
                    {
                        'component': comp,
                        'vehicle_id': vehicle_id or 'Unknown',
                        'rul_hours': round(rul, 1),
                        'rul_km': round(rul_km or 0, 1),
                        'prediction_date': timestamp,
                        'priority': 'MEDIUM'
                    }
                    for comp, vehicle_id, rul, rul_km, timestamp in scheduled_components
                ]
            }
        except Exception as e:
            logger.error(f"Error: {e}")
            return {'urgent': [], 'scheduled': []}
    
    def get_performance_metrics(self, vehicle_id=None):
        """Calculate key performance indicators for fleet or specific vehicle"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build WHERE clause for vehicle filtering
            params = []
            if vehicle_id:
                base_query = """
                    WITH latest_predictions AS (
                        SELECT
                            p.*,
                            ROW_NUMBER() OVER(PARTITION BY p.vehicle_id, p.component ORDER BY p.timestamp DESC) as rn
                        FROM predictions p
                        WHERE p.vehicle_id = ?
                    )
                    SELECT * FROM latest_predictions WHERE rn = 1
                """
                params = [vehicle_id]
            else:
                base_query = """
                    WITH latest_predictions AS (
                        SELECT
                            p.*,
                            ROW_NUMBER() OVER(PARTITION BY p.vehicle_id, p.component ORDER BY p.timestamp DESC) as rn
                        FROM predictions p
                        WHERE p.vehicle_id IS NOT NULL AND p.vehicle_id != 'Unknown'
                    )
                    SELECT * FROM latest_predictions WHERE rn = 1
                """

            # Overall statistics
            cursor.execute(f'''SELECT 
                COUNT(*) as total_predictions,
                COUNT(DISTINCT vehicle_id) as total_vehicles,
                COUNT(DISTINCT component) as total_components,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul,
                AVG(confidence) as avg_confidence
                FROM ({base_query})''', params)
            overall_stats = cursor.fetchone()
            
            # Health distribution
            cursor.execute(f'''SELECT 
                SUM(CASE WHEN predicted_rul >= 400 THEN 1 ELSE 0 END) as excellent,
                SUM(CASE WHEN predicted_rul >= 300 AND predicted_rul < 400 THEN 1 ELSE 0 END) as good,
                SUM(CASE WHEN predicted_rul >= 200 AND predicted_rul < 300 THEN 1 ELSE 0 END) as fair,
                SUM(CASE WHEN predicted_rul >= 100 AND predicted_rul < 200 THEN 1 ELSE 0 END) as poor,
                SUM(CASE WHEN predicted_rul < 100 THEN 1 ELSE 0 END) as critical
                FROM ({base_query})''', params)
            health_dist = cursor.fetchone()
            
            # Recent activity (last 7 days)
            recent_where = f"WHERE timestamp >= datetime('now', '-7 days')"
            if vehicle_id:
                recent_where += f" AND vehicle_id = ?"
                recent_params = [vehicle_id]
            else:
                recent_params = []
            
            cursor.execute(f'''SELECT COUNT(*) FROM predictions {recent_where}''', recent_params)
            recent_activity = cursor.fetchone()[0]
            
            conn.close()
            
            total_pred, total_vehicles, total_components, avg_rul, avg_rul_km, min_rul, max_rul, avg_conf = overall_stats
            excellent, good, fair, poor, critical = health_dist
            
            # Calculate health score
            total_components_with_health = excellent + good + fair + poor + critical
            health_score = round(((excellent + good) / total_components_with_health) * 100, 1) if total_components_with_health > 0 else 0
            
            return {
                'vehicle_id': vehicle_id or 'Fleet',
                'total_predictions': total_pred or 0,
                'total_vehicles': total_vehicles or 0,
                'total_components': total_components or 0,
                'avg_rul_hours': round(avg_rul or 0, 1),
                'avg_rul_km': round(avg_rul_km or 0, 1),
                'min_rul_hours': round(min_rul or 0, 1),
                'max_rul_hours': round(max_rul or 0, 1),
                'avg_confidence': round(avg_conf or 0, 2),
                'health_score': health_score,
                'health_distribution': {
                    'excellent': excellent or 0,
                    'good': good or 0,
                    'fair': fair or 0,
                    'poor': poor or 0,
                    'critical': critical or 0
                },
                'recent_activity_7days': recent_activity or 0
            }
        except Exception as e:
            logger.error(f"Error: {e}")
            return {}
    
    def get_sensor_correlation_analysis(self, vehicle_id=None):
        """Analyze correlation between sensor values and RUL for fleet or specific vehicle"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build WHERE clause for vehicle filtering
            where_clause = ""
            params = []
            if vehicle_id:
                where_clause = "WHERE vehicle_id = ?"
                params = [vehicle_id]
            
            # Get sensor data grouped by component
            cursor.execute(f'''SELECT 
                component,
                sensor_type,
                AVG(sensor_value) as avg_sensor_value,
                AVG(predicted_rul) as avg_rul,
                COUNT(*) as count
                FROM predictions {where_clause}
                GROUP BY component, sensor_type
                ORDER BY avg_rul ASC
                LIMIT 20''', params)
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'component': comp,
                    'sensor_type': sensor_type,
                    'avg_sensor_value': round(avg_sensor, 2),
                    'avg_rul': round(avg_rul, 1),
                    'sample_count': count,
                    'correlation': 'NEGATIVE' if avg_sensor > 0 and avg_rul < 200 else 'POSITIVE' if avg_sensor > 0 and avg_rul > 300 else 'NEUTRAL'
                }
                for comp, sensor_type, avg_sensor, avg_rul, count in rows
            ]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_vehicle_analytics_summary(self):
        """Get analytics summary for all vehicles"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get all vehicles with their analytics
            cursor.execute('''SELECT 
                vehicle_id,
                COUNT(*) as total_predictions,
                COUNT(DISTINCT component) as component_count,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul,
                AVG(confidence) as avg_confidence,
                vehicle_category,
                MAX(timestamp) as last_updated
                FROM predictions 
                WHERE vehicle_id IS NOT NULL AND vehicle_id != 'Unknown'
                GROUP BY vehicle_id
                ORDER BY avg_rul DESC''')
            rows = cursor.fetchall()
            conn.close()
            
            vehicles = []
            for row in rows:
                vehicle_id, total_pred, comp_count, avg_rul, avg_rul_km, min_rul, max_rul, avg_conf, vehicle_cat, last_updated = row
                
                # Determine health status
                if min_rul < 100:
                    health_status = 'CRITICAL'
                    health_color = 'danger'
                elif min_rul < 200:
                    health_status = 'WARNING'
                    health_color = 'warning'
                else:
                    health_status = 'HEALTHY'
                    health_color = 'success'
                
                vehicles.append({
                    'vehicle_id': vehicle_id,
                    'total_predictions': total_pred,
                    'component_count': comp_count,
                    'avg_rul_hours': round(avg_rul or 0, 1),
                    'avg_rul_km': round(avg_rul_km or 0, 1),
                    'min_rul_hours': round(min_rul or 0, 1),
                    'max_rul_hours': round(max_rul or 0, 1),
                    'avg_confidence': round(avg_conf or 0, 2),
                    'health_status': health_status,
                    'health_color': health_color,
                    'vehicle_category': vehicle_cat or 'passenger_car',
                    'last_updated': last_updated
                })
            
            return vehicles
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_vehicle_component_analysis(self, vehicle_id):
        """Get detailed component analysis for a specific vehicle"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get component details for specific vehicle
            cursor.execute('''SELECT 
                component,
                sensor_type,
                AVG(sensor_value) as avg_sensor_value,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul,
                COUNT(*) as prediction_count,
                AVG(confidence) as avg_confidence,
                MAX(timestamp) as last_prediction
                FROM predictions 
                WHERE vehicle_id = ?
                GROUP BY component, sensor_type
                ORDER BY avg_rul ASC''', (vehicle_id,))
            rows = cursor.fetchall()
            conn.close()
            
            components = []
            for row in rows:
                comp, sensor_type, avg_sensor, avg_rul, avg_rul_km, min_rul, max_rul, pred_count, avg_conf, last_pred = row
                
                # Determine risk level
                if min_rul < 100:
                    risk_level = 'HIGH'
                    risk_color = 'danger'
                elif min_rul < 200:
                    risk_level = 'MEDIUM'
                    risk_color = 'warning'
                else:
                    risk_level = 'LOW'
                    risk_color = 'success'
                
                components.append({
                    'component': comp,
                    'sensor_type': sensor_type,
                    'avg_sensor_value': round(avg_sensor or 0, 2),
                    'avg_rul_hours': round(avg_rul or 0, 1),
                    'avg_rul_km': round(avg_rul_km or 0, 1),
                    'min_rul_hours': round(min_rul or 0, 1),
                    'max_rul_hours': round(max_rul or 0, 1),
                    'prediction_count': pred_count,
                    'avg_confidence': round(avg_conf or 0, 2),
                    'risk_level': risk_level,
                    'risk_color': risk_color,
                    'last_prediction': last_pred
                })
            
            return components
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def get_vehicle_health_analysis(self, vehicle_id):
        """Get health analysis for specific vehicle"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT 
                CASE 
                    WHEN predicted_rul >= 400 THEN 'excellent'
                    WHEN predicted_rul >= 300 THEN 'good'
                    WHEN predicted_rul >= 200 THEN 'fair'
                    WHEN predicted_rul >= 100 THEN 'poor'
                    ELSE 'critical'
                END as health_status,
                COUNT(*) as count
                FROM predictions
                WHERE vehicle_id = ?
                GROUP BY health_status''', (vehicle_id,))
            rows = cursor.fetchall()
            conn.close()
            
            return {
                'vehicle_id': vehicle_id,
                'data': [
                    {'status': status, 'count': cnt}
                    for status, cnt in rows
                ]
            }
        except Exception as e:
            logger.error(f"Error in vehicle health analysis: {e}")
            return {'vehicle_id': vehicle_id, 'data': []}
    
    def get_vehicle_cost_estimate(self, vehicle_id):
        """Get cost estimate for specific vehicle"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''SELECT 
                SUM(CASE WHEN predicted_rul < 100 THEN 1 ELSE 0 END) as critical_count,
                SUM(CASE WHEN predicted_rul >= 100 AND predicted_rul < 200 THEN 1 ELSE 0 END) as high_count,
                SUM(CASE WHEN predicted_rul >= 200 AND predicted_rul < 300 THEN 1 ELSE 0 END) as medium_count,
                SUM(CASE WHEN predicted_rul >= 300 THEN 1 ELSE 0 END) as low_count
                FROM predictions
                WHERE vehicle_id = ?''', (vehicle_id,))
            row = cursor.fetchone()
            conn.close()
            
            critical_count, high_count, medium_count, low_count = row
            
            critical_c = (critical_count or 0) * 5000
            high_c = (high_count or 0) * 2000
            medium_c = (medium_count or 0) * 1000
            low_c = (low_count or 0) * 500
            total_cost = critical_c + high_c + medium_c + low_c
            
            return {
                'vehicle_id': vehicle_id,
                'critical': critical_c,
                'high': high_c,
                'medium': medium_c,
                'low': low_c,
                'total': total_cost,
                'component_counts': {
                    'critical': critical_count or 0,
                    'high': high_count or 0,
                    'medium': medium_count or 0,
                    'low': low_count or 0
                }
            }
        except Exception as e:
            logger.error(f"Error in vehicle cost estimate: {e}")
            return {
                'vehicle_id': vehicle_id,
                'critical': 0,
                'high': 0,
                'medium': 0,
                'low': 0,
                'total': 0,
                'component_counts': {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
            }
    
    def get_overall_dashboard(self):
        """Get comprehensive overall dashboard data for fleet"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Use a CTE to get the latest prediction for each component of each vehicle
            base_query = """
                WITH latest_predictions AS (
                    SELECT
                        p.*,
                        ROW_NUMBER() OVER(PARTITION BY vehicle_id, component ORDER BY timestamp DESC) as rn
                    FROM predictions p
                    WHERE p.vehicle_id IS NOT NULL AND p.vehicle_id != 'Unknown'
                )
                SELECT * FROM latest_predictions WHERE rn = 1
            """
            
            # Overall fleet statistics
            cursor.execute(f'''SELECT 
                COUNT(*) as total_predictions,
                COUNT(DISTINCT vehicle_id) as total_vehicles,
                COUNT(DISTINCT component) as total_components,
                COUNT(DISTINCT sensor_type) as total_sensor_types,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul,
                AVG(confidence) as avg_confidence
                FROM ({base_query})''')
            
            fleet_stats = cursor.fetchone()
            
            # Health distribution
            cursor.execute(f'''SELECT 
                SUM(CASE WHEN predicted_rul >= 400 THEN 1 ELSE 0 END) as excellent,
                SUM(CASE WHEN predicted_rul >= 300 AND predicted_rul < 400 THEN 1 ELSE 0 END) as good,
                SUM(CASE WHEN predicted_rul >= 200 AND predicted_rul < 300 THEN 1 ELSE 0 END) as fair,
                SUM(CASE WHEN predicted_rul >= 100 AND predicted_rul < 200 THEN 1 ELSE 0 END) as poor,
                SUM(CASE WHEN predicted_rul < 100 THEN 1 ELSE 0 END) as critical
                FROM ({base_query})''')
            
            health_dist = cursor.fetchone()
            
            # Vehicle category breakdown
            cursor.execute('''SELECT 
                vehicle_category,
                COUNT(DISTINCT vehicle_id) as vehicle_count,
                COUNT(*) as prediction_count,
                AVG(predicted_rul) as avg_rul
                FROM predictions
                WHERE vehicle_id IS NOT NULL AND vehicle_id != 'Unknown' AND vehicle_category IS NOT NULL
                GROUP BY vehicle_category''')
            
            category_data = cursor.fetchall()
            
            # Top critical components
            cursor.execute('''SELECT 
                component,
                COUNT(*) as count,
                AVG(predicted_rul) as avg_rul,
                MIN(predicted_rul) as min_rul
                FROM predictions
                WHERE vehicle_id IS NOT NULL AND vehicle_id != 'Unknown'
                GROUP BY component''')
            
            all_components = cursor.fetchall()
            critical_components = []
            for comp, cnt, avg_r, min_r in all_components:
                if (min_r or 0) < 150 or (avg_r or 0) < 200:
                    critical_components.append((comp, cnt, avg_r, min_r))
            critical_components.sort(key=lambda x: (x[3] or 999, x[2] or 999))
            critical_components = critical_components[:5]
            
            # Recent activity
            cursor.execute('''SELECT COUNT(*) FROM predictions 
                WHERE timestamp >= datetime('now', '-7 days')
                AND vehicle_id IS NOT NULL AND vehicle_id != 'Unknown' ''')
            recent_7days = cursor.fetchone()[0]
            
            cursor.execute('''SELECT COUNT(*) FROM predictions 
                WHERE timestamp >= datetime('now', '-30 days')
                AND vehicle_id IS NOT NULL AND vehicle_id != 'Unknown' ''')
            recent_30days = cursor.fetchone()[0]
            
            # Vehicles needing attention
            cursor.execute('''SELECT COUNT(DISTINCT vehicle_id) FROM predictions
                WHERE predicted_rul < 150
                AND vehicle_id IS NOT NULL AND vehicle_id != 'Unknown' ''')
            vehicles_needing_attention = cursor.fetchone()[0]
            
            # Overall cost estimate
            cost_data = self.get_cost_estimate()
            
            conn.close()
            
            total_pred, total_vehicles, total_components, total_sensors, avg_rul, avg_rul_km, min_rul, max_rul, avg_conf = fleet_stats
            excellent, good, fair, poor, critical = health_dist
            
            total_with_health = excellent + good + fair + poor + critical
            health_score = round(((excellent + good) / total_with_health) * 100, 1) if total_with_health > 0 else 0
            critical_percentage = round((critical / total_with_health) * 100, 1) if total_with_health > 0 else 0
            
            category_breakdown = []
            for cat, veh_count, pred_count, avg_r in category_data:
                category_breakdown.append({
                    'category': cat or 'Unknown',
                    'vehicle_count': veh_count,
                    'prediction_count': pred_count,
                    'avg_rul': round(avg_r or 0, 1)
                })
            
            critical_comp_list = []
            for comp, cnt, avg_r, min_r in critical_components:
                critical_comp_list.append({
                    'component': comp,
                    'count': cnt,
                    'avg_rul': round(avg_r or 0, 1),
                    'min_rul': round(min_r or 0, 1)
                })
            
            return {
                'fleet_overview': {
                    'total_predictions': total_pred or 0,
                    'total_vehicles': total_vehicles or 0,
                    'total_components': total_components or 0,
                    'total_sensor_types': total_sensors or 0,
                    'avg_rul_hours': round(avg_rul or 0, 1),
                    'avg_rul_km': round(avg_rul_km or 0, 1),
                    'min_rul_hours': round(min_rul or 0, 1),
                    'max_rul_hours': round(max_rul or 0, 1),
                    'avg_confidence': round(avg_conf or 0, 2)
                },
                'health_status': {
                    'health_score': health_score,
                    'critical_percentage': critical_percentage,
                    'distribution': {
                        'excellent': excellent or 0,
                        'good': good or 0,
                        'fair': fair or 0,
                        'poor': poor or 0,
                        'critical': critical or 0,
                        'total': total_with_health
                    },
                    'healthy_count': excellent + good,
                    'at_risk_count': fair + poor,
                    'critical_count': critical
                },
                'vehicle_categories': category_breakdown,
                'critical_components': critical_comp_list,
                'activity': {
                    'predictions_7days': recent_7days or 0,
                    'predictions_30days': recent_30days or 0
                },
                'alerts': {
                    'vehicles_needing_attention': vehicles_needing_attention or 0,
                    'has_critical_components': len(critical_comp_list) > 0,
                    'fleet_health_status': 'CRITICAL' if critical_percentage > 10 else 'WARNING' if critical_percentage > 5 else 'HEALTHY'
                },
                'cost_estimate': cost_data
            }
        except Exception as e:
            logger.error(f"Error getting overall dashboard: {e}")
            return {
                'fleet_overview': {},
                'health_status': {},
                'vehicle_categories': [],
                'critical_components': [],
                'activity': {},
                'alerts': {},
                'cost_estimate': {}
            }
    
    def get_component_rul_evolution(self, component=None, days=30):
        """Get RUL evolution for specific component or top components over time"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Determine components to track
            if component:
                components_to_track = [component]
            else:
                # Get top 5 components by prediction count
                cursor.execute('''SELECT component, COUNT(*) as count
                    FROM predictions
                    GROUP BY component
                    ORDER BY count DESC
                    LIMIT 5''')
                rows = cursor.fetchall()
                components_to_track = [row[0] for row in rows]
            
            if not components_to_track:
                conn.close()
                return []
            
            since = (datetime.now() - timedelta(days=days)).isoformat()
            
            evolution_data = []
            for comp in components_to_track:
                cursor.execute('''SELECT 
                    DATE(timestamp) as date,
                    AVG(predicted_rul) as avg_rul,
                    AVG(predicted_rul_km) as avg_rul_km,
                    MIN(predicted_rul) as min_rul,
                    MAX(predicted_rul) as max_rul,
                    COUNT(*) as count
                    FROM predictions
                    WHERE component = ? AND timestamp >= ?
                    GROUP BY DATE(timestamp)
                    ORDER BY date''', (comp, since))
                rows = cursor.fetchall()
                
                dates = [str(row[0]) for row in rows]
                avg_ruls = [round(row[1] or 0, 1) for row in rows]
                min_ruls = [round(row[3] or 0, 1) for row in rows]
                max_ruls = [round(row[4] or 0, 1) for row in rows]
                counts = [row[5] for row in rows]
                
                # Calculate trend
                trend = 'stable'
                if len(avg_ruls) >= 3:
                    tail_avg = sum(avg_ruls[-3:]) / 3
                    head_avg = sum(avg_ruls[:3]) / 3
                    diff = tail_avg - head_avg
                    if diff > 15: 
                        trend = 'improving'
                    elif diff < -15: 
                        trend = 'declining'
                
                evolution_data.append({
                    'component': comp,
                    'dates': dates,
                    'avg_rul': avg_ruls,
                    'min_rul': min_ruls,
                    'max_rul': max_ruls,
                    'count': counts,
                    'trend': trend,
                    'current_avg_rul': avg_ruls[-1] if avg_ruls else 0
                })
            
            conn.close()
            return evolution_data
            
        except Exception as e:
            logger.error(f"Error getting component RUL evolution: {e}")
            return []
    
    def get_vehicle_rul_evolution(self, days=30, limit=5):
        """Get RUL evolution for top vehicles over time (by prediction count)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT vehicle_id, COUNT(*) as cnt
                              FROM predictions
                              WHERE vehicle_id IS NOT NULL AND vehicle_id != 'Unknown'
                              GROUP BY vehicle_id
                              ORDER BY cnt DESC
                              LIMIT ?''', (limit,))
            vehicles = [row[0] for row in cursor.fetchall()]
            if not vehicles:
                conn.close()
                return []
            since = (datetime.now() - timedelta(days=days)).isoformat()
            result = []
            for vid in vehicles:
                cursor.execute('''SELECT DATE(timestamp) as date,
                                         AVG(predicted_rul) as avg_rul,
                                         AVG(predicted_rul_km) as avg_rul_km,
                                         MIN(predicted_rul) as min_rul,
                                         MAX(predicted_rul) as max_rul,
                                         COUNT(*) as count
                                  FROM predictions
                                  WHERE vehicle_id = ? AND timestamp >= ?
                                  GROUP BY DATE(timestamp)
                                  ORDER BY date''', (vid, since))
                rows = cursor.fetchall()
                dates = [str(r[0]) for r in rows]
                avg_ruls = [round((r[1] or 0), 1) for r in rows]
                min_ruls = [round((r[3] or 0), 1) for r in rows]
                max_ruls = [round((r[4] or 0), 1) for r in rows]
                counts = [r[5] for r in rows]
                # Simple 3-point trend
                trend = 'stable'
                if len(avg_ruls) >= 3:
                    tail_avg = sum(avg_ruls[-3:]) / 3
                    head_avg = sum(avg_ruls[:3]) / 3
                    diff = tail_avg - head_avg
                    if diff > 15:
                        trend = 'improving'
                    elif diff < -15:
                        trend = 'declining'
                result.append({
                    'vehicle_id': vid,
                    'dates': dates,
                    'avg_rul': avg_ruls,
                    'min_rul': min_ruls,
                    'max_rul': max_ruls,
                    'count': counts,
                    'trend': trend,
                    'current_avg_rul': avg_ruls[-1] if avg_ruls else 0
                })
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error getting vehicle RUL evolution: {e}")
            return []
    
    def get_rul_distribution_by_sensor(self):
        """Get RUL distribution grouped by sensor type to understand which sensors indicate health"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''SELECT 
                sensor_type,
                COUNT(*) as total_count,
                AVG(predicted_rul) as avg_rul,
                AVG(predicted_rul_km) as avg_rul_km,
                MIN(predicted_rul) as min_rul,
                MAX(predicted_rul) as max_rul,
                AVG(sensor_value) as avg_sensor_value,
                COUNT(CASE WHEN predicted_rul < 100 THEN 1 END) as critical_count,
                COUNT(CASE WHEN predicted_rul >= 100 AND predicted_rul < 200 THEN 1 END) as warning_count,
                COUNT(CASE WHEN predicted_rul >= 200 THEN 1 END) as healthy_count
                FROM predictions
                WHERE sensor_type IS NOT NULL
                GROUP BY sensor_type
                HAVING total_count >= 5
                ORDER BY avg_rul ASC''')
            
            rows = cursor.fetchall()
            conn.close()
            
            result = []
            for row in rows:
                sensor_type, total, avg_rul, avg_rul_km, min_rul, max_rul, avg_sensor, critical, warning, healthy = row
                
                # Calculate health percentage
                if total > 0:
                    critical_pct = round((critical / total) * 100, 1)
                    warning_pct = round((warning / total) * 100, 1)
                    healthy_pct = round((healthy / total) * 100, 1)
                else:
                    critical_pct = warning_pct = healthy_pct = 0
                
                # Determine overall health indicator
                if critical_pct > 30:
                    health_indicator = 'CRITICAL'
                elif warning_pct > 40:
                    health_indicator = 'WARNING'
                else:
                    health_indicator = 'HEALTHY'
                
                result.append({
                    'sensor_type': sensor_type,
                    'total_count': total,
                    'avg_rul': round(avg_rul or 0, 1),
                    'avg_rul_km': round(avg_rul_km or 0, 1),
                    'min_rul': round(min_rul or 0, 1),
                    'max_rul': round(max_rul or 0, 1),
                    'avg_sensor_value': round(avg_sensor or 0, 2),
                    'health_distribution': {
                        'critical': critical or 0,
                        'warning': warning or 0,
                        'healthy': healthy or 0
                    },
                    'health_percentages': {
                        'critical': critical_pct,
                        'warning': warning_pct,
                        'healthy': healthy_pct
                    },
                    'health_indicator': health_indicator
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting RUL distribution by sensor: {e}")
            return []

    def get_vehicle_dashboard(self, vehicle_id, component):
        """Get all data for the vehicle specific dashboard"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # This is a placeholder for real data.
            # In a real application, you would query your database for this information.
            
            # Maintenance Data
            days_since_inspection = 25
            last_repair_date = "2023-11-05"
            predicted_maintenance_date = "2026-11-05"
            risk_of_breakdown = "Low"

            # Usage Data
            avg_daily_usage_hrs = 2.5
            fleet_avg_usage_hrs = 2.25

            # Telemetry Data
            avg_temperature_celsius = 90
            fleet_avg_temperature_celsius = 94

            # Cost Data
            cumulative_lifetime_cost = 1500
            fleet_avg_cost = 1000

            # RUL Data
            predicted_rul_years = 10
            rul_range_years = [8, 12]

            # Trends Data
            engine_usage_labels = ["Month 6", "Month 12", "Month 18", "Month 24"]
            engine_usage_data = [1.8, 2.5, 2.8, 2.2]

            conn.close()

            return {
                'maintenance': {
                    'days_since_inspection': days_since_inspection,
                    'last_repair_date': last_repair_date,
                    'predicted_maintenance_date': predicted_maintenance_date,
                    'risk_of_breakdown': risk_of_breakdown,
                },
                'usage': {
                    'avg_daily_usage_hrs': avg_daily_usage_hrs,
                    'fleet_avg_usage_hrs': fleet_avg_usage_hrs,
                },
                'telemetry': {
                    'avg_temperature_celsius': avg_temperature_celsius,
                    'fleet_avg_temperature_celsius': fleet_avg_temperature_celsius,
                },
                'cost': {
                    'cumulative_lifetime_cost': cumulative_lifetime_cost,
                    'fleet_avg_cost': fleet_avg_cost,
                },
                'rul': {
                    'predicted_rul_years': predicted_rul_years,
                    'rul_range_years': rul_range_years,
                },
                'trends': {
                    'engine_usage': {
                        'labels': engine_usage_labels,
                        'data': engine_usage_data,
                    }
                }
            }

        except Exception as e:
            logger.error(f"Error getting vehicle dashboard data: {e}")
            return {}


@analytics_bp.route('/trends')
def analytics_trends():
    try:
        days = request.args.get('days', 30, type=int)
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_trends(days)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/distribution')
def analytics_distribution():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_component_distribution()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/health')
def analytics_health():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_health_analysis()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/recommendations')
def analytics_recommendations():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_recommendations()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/cost')
def analytics_cost():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_cost_estimate()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/vehicle-categories')
def analytics_vehicle_categories():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_category_analysis()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/failure-prediction')
def analytics_failure_prediction():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_failure_prediction_analysis()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/maintenance-schedule')
def analytics_maintenance_schedule():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_maintenance_schedule_optimization()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/performance-metrics')
def analytics_performance_metrics():
    try:
        vehicle_id = request.args.get('vehicle_id', None)
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_performance_metrics(vehicle_id)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/sensor-correlation')
def analytics_sensor_correlation():
    try:
        vehicle_id = request.args.get('vehicle_id', None)
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_sensor_correlation_analysis(vehicle_id)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/vehicle-summary')
def analytics_vehicle_summary():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_analytics_summary()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/vehicle/<vehicle_id>/components')
def analytics_vehicle_components(vehicle_id):
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_component_analysis(vehicle_id)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/vehicle/<vehicle_id>/health')
def analytics_vehicle_health(vehicle_id):
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_health_analysis(vehicle_id)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/vehicle/<vehicle_id>/cost')
def analytics_vehicle_cost(vehicle_id):
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_cost_estimate(vehicle_id)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/overall-dashboard')
def analytics_overall_dashboard():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_overall_dashboard()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/component-rul-evolution')
def analytics_component_rul_evolution():
    try:
        component = request.args.get('component', None)
        days = request.args.get('days', 30, type=int)
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_component_rul_evolution(component, days)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/sensor-rul-distribution')
def analytics_sensor_rul_distribution():
    try:
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_rul_distribution_by_sensor()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/vehicle-rul-evolution')
def analytics_vehicle_rul_evolution():
    try:
        days = request.args.get('days', 30, type=int)
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_rul_evolution(days)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/vehicle-dashboard')
def vehicle_dashboard():
    try:
        vehicle_id = request.args.get('vehicle_id')
        component = request.args.get('component')
        a = Analytics(Config.DB_PATH)
        return jsonify({'success': True, 'data': a.get_vehicle_dashboard(vehicle_id, component)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
