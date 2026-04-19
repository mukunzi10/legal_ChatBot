"""
Document Analysis Route — POST /api/analyze/document
Accepts PDF or TXT uploads and returns structured legal analysis.
Role-gated: available to law_student and professional_lawyer only.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.services.document_analyzer import DocumentAnalyzer
from app.services.nlp_service import nlp_service

analyze_bp = Blueprint('analyze', __name__, url_prefix='/api/analyze')

# Initialize document analyzer
document_analyzer = DocumentAnalyzer(nlp_service.retrieval_engine)


@analyze_bp.route('/document', methods=['POST'])
@jwt_required()
def analyze_document():
    claims = get_jwt()
    session_role = claims.get('session_role') or request.form.get('session_role', 'citizen')

    # Gate: only law_student and professional_lawyer
    if session_role not in ('law_student', 'professional_lawyer'):
        return jsonify({'error': 'Document analysis is available for law students and legal professionals only.'}), 403

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded. Please attach a PDF or TXT file.'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No file selected.'}), 400

    # Check file size (max 5MB)
    file_bytes = file.read()
    if len(file_bytes) > 5 * 1024 * 1024:
        return jsonify({'error': 'File size exceeds 5MB limit.'}), 400

    # Check file extension
    if not file.filename.lower().endswith(('.pdf', '.txt')):
        return jsonify({'error': 'Unsupported file format. Please upload PDF or TXT files only.'}), 400

    result = document_analyzer.analyze(
        file_bytes=file_bytes,
        filename=file.filename,
        role=session_role
    )

    if not result.get('success'):
        return jsonify(result), 400

    return jsonify(result), 200
