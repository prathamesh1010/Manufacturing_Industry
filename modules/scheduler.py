"""Scheduler Module"""
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import sqlite3
import logging
from config import Config

logger = logging.getLogger(__name__)

scheduler_bp = Blueprint('scheduler', __name__)


class Scheduler:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''CREATE TABLE IF NOT EXISTS maintenance_schedule (
                id INTEGER PRIMARY KEY, vehicle_id TEXT, component TEXT, predicted_rul REAL,
                scheduled_date TEXT, status TEXT, priority TEXT, notes TEXT, created_at TEXT)''')
            
            # Add vehicle_id column if it doesn't exist (migration for existing databases)
            try:
                cursor.execute('ALTER TABLE maintenance_schedule ADD COLUMN vehicle_id TEXT')
                logger.info("Added vehicle_id column to existing maintenance_schedule table")
            except sqlite3.OperationalError:
                # Column already exists
                pass
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Error: {e}")
    
    def get_upcoming(self, days=30, vehicle_id=None):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            end = (datetime.now() + timedelta(days=days)).isoformat()
            
            if vehicle_id:
                cursor.execute('''SELECT * FROM maintenance_schedule 
                    WHERE scheduled_date <= ? AND status = 'pending' AND vehicle_id = ? 
                    ORDER BY scheduled_date LIMIT 50''',
                    (end, vehicle_id))
            else:
                cursor.execute('''SELECT * FROM maintenance_schedule 
                    WHERE scheduled_date <= ? AND status = 'pending' ORDER BY scheduled_date LIMIT 50''',
                    (end,))
            
            rows = cursor.fetchall()
            conn.close()
            cols = ['id', 'vehicle_id', 'component', 'predicted_rul', 'scheduled_date', 'status', 'priority', 'notes', 'created_at']
            return [dict(zip(cols, row)) for row in rows]
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def add_task(self, component, predicted_rul, scheduled_date, priority='medium', notes='', vehicle_id=None):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO maintenance_schedule 
                (vehicle_id, component, predicted_rul, scheduled_date, status, priority, notes, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)''',
                (vehicle_id, component, predicted_rul, scheduled_date, priority, notes, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error: {e}")
            return False
    
    def complete_task(self, task_id):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''UPDATE maintenance_schedule SET status = 'completed' WHERE id = ?''', (task_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error: {e}")
            return False
    
    def delete_task(self, task_id):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''DELETE FROM maintenance_schedule WHERE id = ?''', (task_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error: {e}")
            return False


@scheduler_bp.route('/upcoming')
def scheduler_upcoming():
    try:
        days = request.args.get('days', 30, type=int)
        vehicle_id = request.args.get('vehicle_id', None)
        s = Scheduler(Config.DB_PATH)
        data = s.get_upcoming(days, vehicle_id)
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@scheduler_bp.route('/add', methods=['POST'])
def scheduler_add():
    try:
        data = request.json
        s = Scheduler(Config.DB_PATH)
        success = s.add_task(
            data.get('component'),
            data.get('predicted_rul', 0),
            data.get('scheduled_date'),
            data.get('priority', 'medium'),
            data.get('notes', ''),
            data.get('vehicle_id')
        )
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@scheduler_bp.route('/complete', methods=['POST'])
def scheduler_complete():
    try:
        data = request.json
        s = Scheduler(Config.DB_PATH)
        success = s.complete_task(data.get('task_id'))
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@scheduler_bp.route('/delete', methods=['POST'])
def scheduler_delete():
    try:
        data = request.json
        s = Scheduler(Config.DB_PATH)
        success = s.delete_task(data.get('task_id'))
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

