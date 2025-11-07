"""Fleet Dashboard Module"""
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import sqlite3
import logging
from config import Config

logger = logging.getLogger(__name__)

fleet_bp = Blueprint('fleet', __name__)


class FleetDashboard:
    def __init__(self, db_path):
        self.db_path = db_path
    
    def get_overview(self, limit=100):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT component, predicted_rul, predicted_rul_km, recommendation, timestamp, confidence, vehicle_category
                FROM predictions ORDER BY timestamp DESC LIMIT ?''', (limit,))
            records = cursor.fetchall()
            conn.close()
            
            unhealthy_records = [r for r in records if r[1] < 200]  # r[1] is predicted_rul
            
            if not unhealthy_records:
                return {'total_predictions': 0, 'avg_rul': 0, 'avg_rul_km': 0, 'critical_count': 0, 
                       'warning_count': 0, 'normal_count': 0, 'health_score': 100}
            
            ruls = []
            ruls_km = []
            critical = warning = normal = 0
            for _, rul, rul_km, rec, _, _, vehicle_category in unhealthy_records:
                ruls.append(rul)
                if rul_km:
                    ruls_km.append(rul_km)
                # Classify based on RUL ranges
                if rul < 100:  # Critical: less than 100 hours
                    critical += 1
                elif rul < 200:  # Warning: less than 200 hours
                    warning += 1
                else:  # Normal: 200+ hours (should be 0 with the filter)
                    normal += 1
            
            avg_rul_km = round((sum(ruls_km) / len(ruls_km)), 1) if ruls_km else round(((sum(ruls) / len(ruls)) * 40), 1)
            
            total_unhealthy = len(unhealthy_records)
            return {'total_predictions': total_unhealthy, 'avg_rul': round((sum(ruls)/len(ruls)), 1),
                   'avg_rul_km': avg_rul_km,
                   'critical_count': critical, 'warning_count': warning, 'normal_count': normal,
                   'health_score': round(((normal / total_unhealthy) * 100), 1) if total_unhealthy > 0 else 100}
        except Exception as e:
            logger.error(f"Error: {e}")
            return {}
    
    def get_components(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''SELECT component, AVG(predicted_rul), AVG(predicted_rul_km), COUNT(*),
                SUM(CASE WHEN predicted_rul < 50 THEN 1 ELSE 0 END), vehicle_category
                FROM predictions GROUP BY component''')
            rows = cursor.fetchall()
            conn.close()
            
            components = [{'name': c, 'avg_rul': round(a or 0, 1), 
                    'avg_rul_km': round(km or (a or 0) * 40, 1), 
                    'total': t,
                    'critical': cr or 0, 'health': round(min(100, ((a or 0) / 500) * 100), 1),
                    'vehicle_category': vc or 'passenger_car'}
                   for c, a, km, t, cr, vc in rows]
            
            # Filter for unhealthy components
            unhealthy_components = [comp for comp in components if comp['health'] < 100]
            return unhealthy_components
        except Exception as e:
            logger.error(f"Error: {e}")
            return []


@fleet_bp.route('/overview')
def fleet_overview():
    try:
        db = FleetDashboard(Config.DB_PATH)
        return jsonify({'success': True, 'data': db.get_overview()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@fleet_bp.route('/components')
def fleet_components():
    try:
        db = FleetDashboard(Config.DB_PATH)
        return jsonify({'success': True, 'data': db.get_components()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

