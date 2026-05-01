from flask import render_template, Blueprint, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import LostItem, FoundItem, Match, Claim, Voucher
from datetime import datetime, timedelta
from app import db

main = Blueprint('main', __name__)

@main.route('/')
def index():
    recent_lost = LostItem.query.order_by(LostItem.created_at.desc()).limit(5).all()
    recent_found = FoundItem.query.order_by(FoundItem.created_at.desc()).limit(5).all()
    
    total_lost = LostItem.query.count()
    total_found = FoundItem.query.count()
    total_matched = Match.query.filter_by(status='confirmed').count()
    total_claimed = Claim.query.filter_by(status='approved').count()
    
    return render_template('index.html', 
                         recent_lost=recent_lost,
                         recent_found=recent_found,
                         total_lost=total_lost,
                         total_found=total_found,
                         total_matched=total_matched,
                         total_claimed=total_claimed)

@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin():
        return redirect(url_for('admin.admin_dashboard'))
    
    my_lost_items = LostItem.query.filter_by(user_id=current_user.id).all()
    my_found_items = FoundItem.query.filter_by(user_id=current_user.id).all()
    
    my_claims = Claim.query.filter_by(user_id=current_user.id).all()
    my_vouchers = Voucher.query.filter_by(user_id=current_user.id).all()
    
    return render_template('dashboard.html',
                         my_lost_items=my_lost_items,
                         my_found_items=my_found_items,
                         my_claims=my_claims,
                         my_vouchers=my_vouchers)

@main.route('/statistics')
def statistics():
    total_lost = LostItem.query.count()
    total_found = FoundItem.query.count()
    total_matched = Match.query.filter_by(status='confirmed').count()
    total_claimed = Claim.query.filter_by(status='approved').count()
    
    category_stats = db.session.query(
        LostItem.category,
        db.func.count(LostItem.id).label('lost_count'),
        db.func.count(FoundItem.id).label('found_count')
    ).outerjoin(FoundItem, LostItem.category == FoundItem.category).group_by(LostItem.category).all()
    
    last_30_days = datetime.utcnow() - timedelta(days=30)
    recent_lost = LostItem.query.filter(LostItem.created_at >= last_30_days).count()
    recent_found = FoundItem.query.filter(FoundItem.created_at >= last_30_days).count()
    
    return render_template('statistics.html',
                         total_lost=total_lost,
                         total_found=total_found,
                         total_matched=total_matched,
                         total_claimed=total_claimed,
                         category_stats=category_stats,
                         recent_lost=recent_lost,
                         recent_found=recent_found)
