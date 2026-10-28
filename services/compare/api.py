from flask import Blueprint, jsonify
from database.db_manager import query_db

bp = Blueprint("compare_service", __name__)

@bp.route("/list", methods=["GET"])
def get_comparable_products():
    rows = query_db("SELECT * FROM products ORDER BY price DESC")
    return jsonify(rows)