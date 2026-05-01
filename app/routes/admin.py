from flask import render_template, Blueprint, flash, redirect, url_for, request
from flask_login import login_required, current_user
from functools import wraps
from app.models import User, LostItem, FoundItem, Match, Claim, Voucher, ExpiredItem
from app import db
from app.matching import ItemMatcher
from datetime import datetime, timedelta
import uuid

admin = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('需要管理员权限', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin.route('/')
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_lost = LostItem.query.count()
    total_found = FoundItem.query.count()
    total_matched = Match.query.filter_by(status='confirmed').count()
    
    pending_claims = Claim.query.filter_by(status='pending').count()
    active_vouchers = Voucher.query.filter_by(status='active').count()
    
    recent_claims = Claim.query.order_by(Claim.created_at.desc()).limit(10).all()
    recent_matches = Match.query.order_by(Match.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_lost=total_lost,
                         total_found=total_found,
                         total_matched=total_matched,
                         pending_claims=pending_claims,
                         active_vouchers=active_vouchers,
                         recent_claims=recent_claims,
                         recent_matches=recent_matches)

@admin.route('/claims')
@login_required
@admin_required
def list_claims():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    if status == 'all':
        claims = Claim.query.order_by(Claim.created_at.desc()).paginate(page=page, per_page=10)
    else:
        claims = Claim.query.filter_by(status=status).order_by(Claim.created_at.desc()).paginate(page=page, per_page=10)
    
    return render_template('admin/claims.html', claims=claims, current_status=status)

@admin.route('/claims/<int:id>/review', methods=['GET', 'POST'])
@login_required
@admin_required
def review_claim(id):
    claim = Claim.query.get_or_404(id)
    
    if request.method == 'POST':
        action = request.form.get('action')
        admin_remark = request.form.get('admin_remark')
        
        if action == 'approve':
            claim.status = 'approved'
            claim.admin_remark = admin_remark
            
            voucher_code = str(uuid.uuid4())[:8].upper()
            
            if claim.claim_type == 'lost':
                item_title = claim.lost_item.title if claim.lost_item else '未知物品'
            else:
                item_title = claim.found_item.title if claim.found_item else '未知物品'
            
            voucher = Voucher(
                voucher_code=voucher_code,
                claim_id=claim.id,
                user_id=claim.user_id,
                item_type=claim.claim_type,
                item_title=item_title,
                valid_until=datetime.utcnow() + timedelta(days=7)
            )
            
            db.session.add(voucher)
            
            if claim.claim_type == 'lost' and claim.lost_item:
                claim.lost_item.status = 'claimed'
            elif claim.claim_type == 'found' and claim.found_item:
                claim.found_item.status = 'claimed'
            
            flash(f'认领已批准，领取凭证：{voucher_code}', 'success')
            
        elif action == 'reject':
            claim.status = 'rejected'
            claim.admin_remark = admin_remark
            flash('认领已拒绝', 'info')
        
        db.session.commit()
        return redirect(url_for('admin.list_claims'))
    
    return render_template('admin/review_claim.html', claim=claim)

@admin.route('/matches')
@login_required
@admin_required
def list_matches():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    if status == 'all':
        matches = Match.query.order_by(Match.match_score.desc()).paginate(page=page, per_page=10)
    else:
        matches = Match.query.filter_by(status=status).order_by(Match.match_score.desc()).paginate(page=page, per_page=10)
    
    return render_template('admin/matches.html', matches=matches, current_status=status)

@admin.route('/matches/<int:id>/confirm', methods=['POST'])
@login_required
@admin_required
def confirm_match(id):
    match = Match.query.get_or_404(id)
    match.status = 'confirmed'
    db.session.commit()
    flash('匹配已确认', 'success')
    return redirect(url_for('admin.list_matches'))

@admin.route('/matches/<int:id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_match(id):
    match = Match.query.get_or_404(id)
    match.status = 'rejected'
    db.session.commit()
    flash('匹配已标记为无效', 'info')
    return redirect(url_for('admin.list_matches'))

@admin.route('/vouchers')
@login_required
@admin_required
def list_vouchers():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    
    if status == 'all':
        vouchers = Voucher.query.order_by(Voucher.created_at.desc()).paginate(page=page, per_page=10)
    else:
        vouchers = Voucher.query.filter_by(status=status).order_by(Voucher.created_at.desc()).paginate(page=page, per_page=10)
    
    return render_template('admin/vouchers.html', vouchers=vouchers, current_status=status)

@admin.route('/vouchers/<string:code>/verify', methods=['GET', 'POST'])
@login_required
@admin_required
def verify_voucher(code):
    voucher = Voucher.query.filter_by(voucher_code=code).first_or_404()
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'use':
            if voucher.status == 'active' and voucher.valid_until > datetime.utcnow():
                voucher.status = 'used'
                db.session.commit()
                flash('凭证已确认使用', 'success')
            else:
                flash('凭证无效或已过期', 'danger')
        
        return redirect(url_for('admin.list_vouchers'))
    
    return render_template('admin/verify_voucher.html', voucher=voucher)

@admin.route('/expired/process')
@login_required
@admin_required
def process_expired():
    expired_days = 30
    cutoff_date = datetime.utcnow() - timedelta(days=expired_days)
    
    expired_lost = LostItem.query.filter(
        LostItem.status == 'pending',
        LostItem.created_at < cutoff_date
    ).all()
    
    expired_found = FoundItem.query.filter(
        FoundItem.status == 'pending',
        FoundItem.created_at < cutoff_date
    ).all()
    
    processed_count = 0
    
    for item in expired_lost:
        expired_item = ExpiredItem(
            original_id=item.id,
            item_type='lost',
            title=item.title,
            description=item.description,
            category=item.category,
            location=item.lost_location,
            original_time=item.lost_time,
            handler_id=current_user.id,
            handler_remark=f'自动超期处理 - 超过{expired_days}天未处理'
        )
        db.session.add(expired_item)
        item.status = 'expired'
        processed_count += 1
    
    for item in expired_found:
        expired_item = ExpiredItem(
            original_id=item.id,
            item_type='found',
            title=item.title,
            description=item.description,
            category=item.category,
            location=item.found_location,
            original_time=item.found_time,
            handler_id=current_user.id,
            handler_remark=f'自动超期处理 - 超过{expired_days}天未处理'
        )
        db.session.add(expired_item)
        item.status = 'expired'
        processed_count += 1
    
    db.session.commit()
    flash(f'已处理 {processed_count} 条超期记录', 'success')
    return redirect(url_for('admin.admin_dashboard'))

@admin.route('/expired')
@login_required
@admin_required
def list_expired():
    page = request.args.get('page', 1, type=int)
    expired_items = ExpiredItem.query.order_by(ExpiredItem.expired_at.desc()).paginate(page=page, per_page=10)
    return render_template('admin/expired.html', expired_items=expired_items)

@admin.route('/statistics')
@login_required
@admin_required
def statistics():
    total_users = User.query.count()
    total_lost = LostItem.query.count()
    total_found = FoundItem.query.count()
    
    pending_lost = LostItem.query.filter_by(status='pending').count()
    claimed_lost = LostItem.query.filter_by(status='claimed').count()
    expired_lost = LostItem.query.filter_by(status='expired').count()
    
    pending_found = FoundItem.query.filter_by(status='pending').count()
    claimed_found = FoundItem.query.filter_by(status='claimed').count()
    expired_found = FoundItem.query.filter_by(status='expired').count()
    
    total_matches = Match.query.count()
    confirmed_matches = Match.query.filter_by(status='confirmed').count()
    
    total_claims = Claim.query.count()
    approved_claims = Claim.query.filter_by(status='approved').count()
    pending_claims = Claim.query.filter_by(status='pending').count()
    rejected_claims = Claim.query.filter_by(status='rejected').count()
    
    category_stats = db.session.query(
        LostItem.category,
        db.func.count(LostItem.id).label('lost_count')
    ).group_by(LostItem.category).all()
    
    found_category_stats = db.session.query(
        FoundItem.category,
        db.func.count(FoundItem.id).label('found_count')
    ).group_by(FoundItem.category).all()
    
    return render_template('admin/statistics.html',
                         total_users=total_users,
                         total_lost=total_lost,
                         total_found=total_found,
                         pending_lost=pending_lost,
                         claimed_lost=claimed_lost,
                         expired_lost=expired_lost,
                         pending_found=pending_found,
                         claimed_found=claimed_found,
                         expired_found=expired_found,
                         total_matches=total_matches,
                         confirmed_matches=confirmed_matches,
                         total_claims=total_claims,
                         approved_claims=approved_claims,
                         pending_claims=pending_claims,
                         rejected_claims=rejected_claims,
                         category_stats=category_stats,
                         found_category_stats=found_category_stats)

@admin.route('/run_matching', methods=['POST'])
@login_required
@admin_required
def run_matching():
    matches_created = ItemMatcher.run_batch_matching(threshold=0.5)
    flash(f'批量匹配完成，创建了 {matches_created} 个新匹配', 'success')
    return redirect(url_for('admin.list_matches'))
