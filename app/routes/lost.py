from flask import render_template, Blueprint, flash, redirect, url_for, request
from flask_login import login_required, current_user
from app.models import LostItem, Match, Claim
from app import db
from app.matching import ItemMatcher
from datetime import datetime
from werkzeug.utils import secure_filename
import os

lost = Blueprint('lost', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@lost.route('/')
def list_lost():
    page = request.args.get('page', 1, type=int)
    lost_items = LostItem.query.order_by(LostItem.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('lost/list.html', lost_items=lost_items)

@lost.route('/new', methods=['GET', 'POST'])
@login_required
def new_lost():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        lost_location = request.form.get('lost_location')
        lost_time_str = request.form.get('lost_time')
        contact_info = request.form.get('contact_info')
        
        try:
            lost_time = datetime.strptime(lost_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('请输入有效的时间格式', 'danger')
            return redirect(url_for('lost.new_lost'))
        
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                new_filename = f"{timestamp}_{filename}"
                upload_folder = os.path.join('app', 'static', 'images')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, new_filename))
                image_path = new_filename
        
        lost_item = LostItem(
            title=title,
            description=description,
            category=category,
            lost_location=lost_location,
            lost_time=lost_time,
            contact_info=contact_info,
            image_path=image_path,
            user_id=current_user.id
        )
        
        db.session.add(lost_item)
        db.session.commit()
        
        matches = ItemMatcher.find_matches_for_lost_item(lost_item.id)
        
        flash(f'失物登记成功！已找到 {len(matches)} 个可能的匹配项', 'success')
        return redirect(url_for('lost.view_lost', id=lost_item.id))
    
    categories = ['电子设备', '证件卡片', '钱包手袋', '衣物配饰', '学习用品', '钥匙', '其他']
    return render_template('lost/new.html', categories=categories)

@lost.route('/<int:id>')
def view_lost(id):
    lost_item = LostItem.query.get_or_404(id)
    matches = Match.query.filter_by(lost_item_id=id).order_by(Match.match_score.desc()).all()
    claims = Claim.query.filter_by(lost_item_id=id).all()
    return render_template('lost/view.html', lost_item=lost_item, matches=matches, claims=claims)

@lost.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_lost(id):
    lost_item = LostItem.query.get_or_404(id)
    
    if lost_item.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限编辑此失物信息', 'danger')
        return redirect(url_for('lost.view_lost', id=id))
    
    if request.method == 'POST':
        lost_item.title = request.form.get('title')
        lost_item.description = request.form.get('description')
        lost_item.category = request.form.get('category')
        lost_item.lost_location = request.form.get('lost_location')
        lost_time_str = request.form.get('lost_time')
        lost_item.contact_info = request.form.get('contact_info')
        
        try:
            lost_item.lost_time = datetime.strptime(lost_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('请输入有效的时间格式', 'danger')
            return redirect(url_for('lost.edit_lost', id=id))
        
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                new_filename = f"{timestamp}_{filename}"
                upload_folder = os.path.join('app', 'static', 'images')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, new_filename))
                lost_item.image_path = new_filename
        
        db.session.commit()
        
        matches = ItemMatcher.find_matches_for_lost_item(lost_item.id)
        
        flash(f'失物信息更新成功！已找到 {len(matches)} 个可能的匹配项', 'success')
        return redirect(url_for('lost.view_lost', id=id))
    
    categories = ['电子设备', '证件卡片', '钱包手袋', '衣物配饰', '学习用品', '钥匙', '其他']
    return render_template('lost/edit.html', lost_item=lost_item, categories=categories)

@lost.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete_lost(id):
    lost_item = LostItem.query.get_or_404(id)
    
    if lost_item.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限删除此失物信息', 'danger')
        return redirect(url_for('lost.view_lost', id=id))
    
    db.session.delete(lost_item)
    db.session.commit()
    
    flash('失物信息已删除', 'success')
    return redirect(url_for('lost.list_lost'))

@lost.route('/<int:id>/claim', methods=['GET', 'POST'])
@login_required
def claim_lost(id):
    from app.models import ClaimHistory
    
    lost_item = LostItem.query.get_or_404(id)
    
    if lost_item.user_id == current_user.id:
        flash('您不能认领自己登记的失物', 'danger')
        return redirect(url_for('lost.view_lost', id=id))
    
    if lost_item.status == 'claimed':
        flash('该物品已被认领', 'warning')
        return redirect(url_for('lost.view_lost', id=id))
    
    existing_claim = Claim.query.filter(
        Claim.lost_item_id == id,
        Claim.user_id == current_user.id,
        Claim.status.in_([Claim.STATUS_PENDING, Claim.STATUS_REVIEWING, Claim.STATUS_NEED_INFO])
    ).first()
    
    if existing_claim:
        flash('您已提交过认领申请，当前状态：' + existing_claim.get_status_display(), 'warning')
        return redirect(url_for('lost.view_lost', id=id))
    
    if request.method == 'POST':
        description = request.form.get('description', '').strip()
        
        if not description:
            flash('请填写认领说明，详细描述物品特征以帮助审核', 'danger')
            return redirect(url_for('lost.claim_lost', id=id))
        
        claim = Claim(
            lost_item_id=lost_item.id,
            user_id=current_user.id,
            claim_type='lost',
            description=description
        )
        
        db.session.add(claim)
        db.session.flush()
        
        history = ClaimHistory(
            claim_id=claim.id,
            operator_id=current_user.id,
            old_status=None,
            new_status=Claim.STATUS_PENDING,
            action='提交认领申请',
            remark=description
        )
        db.session.add(history)
        db.session.commit()
        
        flash('认领申请已提交，请等待审核。系统会自动记录您的申请历史。', 'success')
        return redirect(url_for('lost.view_lost', id=id))
    
    return render_template('lost/claim.html', lost_item=lost_item)
