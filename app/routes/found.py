from flask import render_template, Blueprint, flash, redirect, url_for, request
from flask_login import login_required, current_user
from app.models import FoundItem, Match, Claim
from app import db
from app.matching import ItemMatcher
from datetime import datetime
from werkzeug.utils import secure_filename
import os

found = Blueprint('found', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@found.route('/')
def list_found():
    page = request.args.get('page', 1, type=int)
    found_items = FoundItem.query.order_by(FoundItem.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('found/list.html', found_items=found_items)

@found.route('/new', methods=['GET', 'POST'])
@login_required
def new_found():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        found_location = request.form.get('found_location')
        found_time_str = request.form.get('found_time')
        contact_info = request.form.get('contact_info')
        
        try:
            found_time = datetime.strptime(found_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('请输入有效的时间格式', 'danger')
            return redirect(url_for('found.new_found'))
        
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
        
        found_item = FoundItem(
            title=title,
            description=description,
            category=category,
            found_location=found_location,
            found_time=found_time,
            contact_info=contact_info,
            image_path=image_path,
            user_id=current_user.id
        )
        
        db.session.add(found_item)
        db.session.commit()
        
        matches = ItemMatcher.find_matches_for_found_item(found_item.id)
        
        flash(f'招领发布成功！已找到 {len(matches)} 个可能的匹配项', 'success')
        return redirect(url_for('found.view_found', id=found_item.id))
    
    categories = ['电子设备', '证件卡片', '钱包手袋', '衣物配饰', '学习用品', '钥匙', '其他']
    return render_template('found/new.html', categories=categories)

@found.route('/<int:id>')
def view_found(id):
    found_item = FoundItem.query.get_or_404(id)
    matches = Match.query.filter_by(found_item_id=id).order_by(Match.match_score.desc()).all()
    claims = Claim.query.filter_by(found_item_id=id).all()
    return render_template('found/view.html', found_item=found_item, matches=matches, claims=claims)

@found.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_found(id):
    found_item = FoundItem.query.get_or_404(id)
    
    if found_item.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限编辑此招领信息', 'danger')
        return redirect(url_for('found.view_found', id=id))
    
    if request.method == 'POST':
        found_item.title = request.form.get('title')
        found_item.description = request.form.get('description')
        found_item.category = request.form.get('category')
        found_item.found_location = request.form.get('found_location')
        found_time_str = request.form.get('found_time')
        found_item.contact_info = request.form.get('contact_info')
        
        try:
            found_item.found_time = datetime.strptime(found_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('请输入有效的时间格式', 'danger')
            return redirect(url_for('found.edit_found', id=id))
        
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                new_filename = f"{timestamp}_{filename}"
                upload_folder = os.path.join('app', 'static', 'images')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, new_filename))
                found_item.image_path = new_filename
        
        db.session.commit()
        
        matches = ItemMatcher.find_matches_for_found_item(found_item.id)
        
        flash(f'招领信息更新成功！已找到 {len(matches)} 个可能的匹配项', 'success')
        return redirect(url_for('found.view_found', id=id))
    
    categories = ['电子设备', '证件卡片', '钱包手袋', '衣物配饰', '学习用品', '钥匙', '其他']
    return render_template('found/edit.html', found_item=found_item, categories=categories)

@found.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete_found(id):
    found_item = FoundItem.query.get_or_404(id)
    
    if found_item.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限删除此招领信息', 'danger')
        return redirect(url_for('found.view_found', id=id))
    
    db.session.delete(found_item)
    db.session.commit()
    
    flash('招领信息已删除', 'success')
    return redirect(url_for('found.list_found'))

@found.route('/<int:id>/claim', methods=['GET', 'POST'])
@login_required
def claim_found(id):
    from app.models import ClaimHistory
    
    found_item = FoundItem.query.get_or_404(id)
    
    if found_item.user_id == current_user.id:
        flash('您不能认领自己发布的招领物品', 'danger')
        return redirect(url_for('found.view_found', id=id))
    
    if found_item.status == 'claimed':
        flash('该物品已被认领', 'warning')
        return redirect(url_for('found.view_found', id=id))
    
    existing_claim = Claim.query.filter(
        Claim.found_item_id == id,
        Claim.user_id == current_user.id,
        Claim.status.in_([Claim.STATUS_PENDING, Claim.STATUS_REVIEWING, Claim.STATUS_NEED_INFO])
    ).first()
    
    if existing_claim:
        flash('您已提交过认领申请，当前状态：' + existing_claim.get_status_display(), 'warning')
        return redirect(url_for('found.view_found', id=id))
    
    if request.method == 'POST':
        description = request.form.get('description', '').strip()
        
        if not description:
            flash('请填写认领说明，详细描述物品特征以帮助审核', 'danger')
            return redirect(url_for('found.claim_found', id=id))
        
        claim = Claim(
            found_item_id=found_item.id,
            user_id=current_user.id,
            claim_type='found',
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
        return redirect(url_for('found.view_found', id=id))
    
    return render_template('found/claim.html', found_item=found_item)
