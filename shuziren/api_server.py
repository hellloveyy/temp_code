#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面部分析报告API服务
从PostgreSQL数据库读取报告数据
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from db_connect import PostgresDB
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # 允许跨域请求


@app.route('/api/reports', methods=['GET'])
def get_reports():
    """
    获取所有报告列表
    可选参数:
    - limit: 限制返回数量
    - offset: 偏移量
    - status: 筛选状态 (3=完成)
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        status = request.args.get('status', None, type=int)
        
        with PostgresDB() as db:
            where_clause = "WHERE is_deleted = false"
            params = []
            
            if status is not None:
                where_clause += " AND status = %s"
                params.append(status)
            
            sql = f"""
                SELECT 
                    id, user_id, organization_id, status, error_msg,
                    title, front_photo_url, side_photo_url,
                    report_content, is_viewed, is_sample,
                    created_at, updated_at
                FROM tb_facial_report
                {where_clause}
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            """
            params.extend([limit, offset])
            
            results = db.execute_query(sql, params)
            
            if results is None:
                return jsonify({'error': '数据库查询失败'}), 500
            
            # 转换日期格式
            reports = []
            for row in results:
                report = dict(row)
                # 转换时间格式为字符串
                if report.get('created_at'):
                    report['created_at'] = str(report['created_at'])
                if report.get('updated_at'):
                    report['updated_at'] = str(report['updated_at'])
                reports.append(report)
            
            return jsonify(reports)
            
    except Exception as e:
        logger.error(f"获取报告列表失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/report/<int:report_id>', methods=['GET'])
def get_report(report_id):
    """
    获取指定ID的报告详情
    """
    try:
        with PostgresDB() as db:
            sql = """
                SELECT 
                    id, user_id, organization_id, status, error_msg,
                    title, front_photo_url, side_photo_url,
                    report_content, is_viewed, is_sample,
                    created_at, updated_at
                FROM tb_facial_report
                WHERE id = %s AND is_deleted = false
            """
            
            results = db.execute_query(sql, (report_id,))
            
            if results is None or len(results) == 0:
                return jsonify({'error': f'未找到ID为 {report_id} 的报告'}), 404
            
            report = dict(results[0])
            
            # 转换时间格式为字符串
            if report.get('created_at'):
                report['created_at'] = str(report['created_at'])
            if report.get('updated_at'):
                report['updated_at'] = str(report['updated_at'])
            
            return jsonify(report)
            
    except Exception as e:
        logger.error(f"获取报告详情失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/user/<int:user_id>/reports', methods=['GET'])
def get_user_reports(user_id):
    """
    获取指定用户的所有报告
    """
    try:
        with PostgresDB() as db:
            sql = """
                SELECT 
                    id, user_id, organization_id, status, error_msg,
                    title, front_photo_url, side_photo_url,
                    report_content, is_viewed, is_sample,
                    created_at, updated_at
                FROM tb_facial_report
                WHERE user_id = %s AND is_deleted = false
                ORDER BY created_at DESC
            """
            
            results = db.execute_query(sql, (user_id,))
            
            if results is None:
                return jsonify({'error': '数据库查询失败'}), 500
            
            reports = []
            for row in results:
                report = dict(row)
                if report.get('created_at'):
                    report['created_at'] = str(report['created_at'])
                if report.get('updated_at'):
                    report['updated_at'] = str(report['updated_at'])
                reports.append(report)
            
            return jsonify(reports)
            
    except Exception as e:
        logger.error(f"获取用户报告失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    print("🚀 启动API服务器...")
    print("📡 API端点:")
    print("  GET  /api/reports           - 获取所有报告列表")
    print("  GET  /api/report/<id>       - 获取指定报告")
    print("  GET  /api/user/<id>/reports - 获取用户的所有报告")
    print("  GET  /health                - 健康检查")
    print()
    print("💡 使用示例:")
    print("  http://localhost:5002/api/report/22")
    print("  http://localhost:5002/api/reports?status=3&limit=10")
    print()
    app.run(debug=True, host='0.0.0.0', port=5002)

