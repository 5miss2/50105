from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime
from app import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='user')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    lost_items = db.relationship('LostItem', backref='owner', lazy='dynamic')
    found_items = db.relationship('FoundItem', backref='finder', lazy='dynamic')
    claims = db.relationship('Claim', backref='claimant', lazy='dynamic', foreign_keys='Claim.user_id')
    reviewed_claims = db.relationship('Claim', backref='reviewer', lazy='dynamic', foreign_keys='Claim.reviewer_id')
    vouchers = db.relationship('Voucher', backref='recipient', lazy='dynamic', foreign_keys='Voucher.user_id')
    used_vouchers = db.relationship('Voucher', backref='operator', lazy='dynamic', foreign_keys='Voucher.used_by')
    claim_histories = db.relationship('ClaimHistory', backref='operator', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def __repr__(self):
        return f'<User {self.username}>'

class LostItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    lost_location = db.Column(db.String(100), nullable=False)
    lost_time = db.Column(db.DateTime, nullable=False)
    contact_info = db.Column(db.String(100), nullable=False)
    image_path = db.Column(db.String(200))
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    matches = db.relationship('Match', backref='lost_item', lazy='dynamic', foreign_keys='Match.lost_item_id')
    claims = db.relationship('Claim', backref='lost_item', lazy='dynamic')
    
    def __repr__(self):
        return f'<LostItem {self.title}>'

class FoundItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    found_location = db.Column(db.String(100), nullable=False)
    found_time = db.Column(db.DateTime, nullable=False)
    contact_info = db.Column(db.String(100), nullable=False)
    image_path = db.Column(db.String(200))
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    matches = db.relationship('Match', backref='found_item', lazy='dynamic', foreign_keys='Match.found_item_id')
    claims = db.relationship('Claim', backref='found_item', lazy='dynamic')
    
    def __repr__(self):
        return f'<FoundItem {self.title}>'

class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lost_item_id = db.Column(db.Integer, db.ForeignKey('lost_item.id'), nullable=False)
    found_item_id = db.Column(db.Integer, db.ForeignKey('found_item.id'), nullable=False)
    match_score = db.Column(db.Float, default=0.0)
    match_reason = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Match {self.id}>'

class Claim(db.Model):
    STATUS_PENDING = 'pending'
    STATUS_REVIEWING = 'reviewing'
    STATUS_NEED_INFO = 'need_info'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CANCELLED = 'cancelled'
    STATUS_SUPERSEDED = 'superseded'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, '待审核'),
        (STATUS_REVIEWING, '审核中'),
        (STATUS_NEED_INFO, '需补充信息'),
        (STATUS_APPROVED, '已批准'),
        (STATUS_REJECTED, '已拒绝'),
        (STATUS_CANCELLED, '已取消'),
        (STATUS_SUPERSEDED, '已失效'),
    ]
    
    id = db.Column(db.Integer, primary_key=True)
    lost_item_id = db.Column(db.Integer, db.ForeignKey('lost_item.id'))
    found_item_id = db.Column(db.Integer, db.ForeignKey('found_item.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    claim_type = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default=STATUS_PENDING)
    admin_remark = db.Column(db.Text)
    previous_status = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    voucher = db.relationship('Voucher', backref='claim', uselist=False)
    history = db.relationship('ClaimHistory', backref='claim', lazy='dynamic', order_by='ClaimHistory.created_at.desc()')
    
    def get_status_display(self):
        for status, display in self.STATUS_CHOICES:
            if status == self.status:
                return display
        return self.status
    
    def can_review(self):
        return self.status in [self.STATUS_PENDING, self.STATUS_REVIEWING, self.STATUS_NEED_INFO]
    
    def can_approve(self):
        return self.status in [self.STATUS_PENDING, self.STATUS_REVIEWING, self.STATUS_NEED_INFO]
    
    def can_reject(self):
        return self.status in [self.STATUS_PENDING, self.STATUS_REVIEWING, self.STATUS_NEED_INFO]
    
    def start_review(self, reviewer_id):
        if self.status == self.STATUS_PENDING:
            self.previous_status = self.status
            self.status = self.STATUS_REVIEWING
            self.reviewer_id = reviewer_id
            return True
        return False
    
    def request_more_info(self, reviewer_id, remark):
        if self.status in [self.STATUS_PENDING, self.STATUS_REVIEWING]:
            self.previous_status = self.status
            self.status = self.STATUS_NEED_INFO
            self.reviewer_id = reviewer_id
            self.admin_remark = remark
            return True
        return False
    
    def approve(self, reviewer_id, remark=None):
        if self.can_approve():
            self.previous_status = self.status
            self.status = self.STATUS_APPROVED
            self.reviewer_id = reviewer_id
            self.reviewed_at = datetime.utcnow()
            if remark:
                self.admin_remark = remark
            return True
        return False
    
    def reject(self, reviewer_id, remark):
        if self.can_reject():
            self.previous_status = self.status
            self.status = self.STATUS_REJECTED
            self.reviewer_id = reviewer_id
            self.reviewed_at = datetime.utcnow()
            self.admin_remark = remark
            return True
        return False
    
    def cancel(self):
        if self.status == self.STATUS_PENDING:
            self.previous_status = self.status
            self.status = self.STATUS_CANCELLED
            return True
        return False
    
    def supersede(self):
        if self.status == self.STATUS_PENDING:
            self.previous_status = self.status
            self.status = self.STATUS_SUPERSEDED
            return True
        return False
    
    def __repr__(self):
        return f'<Claim {self.id}>'

class ClaimHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    claim_id = db.Column(db.Integer, db.ForeignKey('claim.id'), nullable=False)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_old_status_display(self):
        for status, display in Claim.STATUS_CHOICES:
            if status == self.old_status:
                return display
        return self.old_status or '-'
    
    def get_new_status_display(self):
        for status, display in Claim.STATUS_CHOICES:
            if status == self.new_status:
                return display
        return self.new_status
    
    def __repr__(self):
        return f'<ClaimHistory {self.id}>'

class Voucher(db.Model):
    STATUS_ACTIVE = 'active'
    STATUS_USED = 'used'
    STATUS_EXPIRED = 'expired'
    
    id = db.Column(db.Integer, primary_key=True)
    voucher_code = db.Column(db.String(20), unique=True, nullable=False)
    claim_id = db.Column(db.Integer, db.ForeignKey('claim.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_type = db.Column(db.String(20), nullable=False)
    item_title = db.Column(db.String(100), nullable=False)
    valid_until = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default=STATUS_ACTIVE)
    used_at = db.Column(db.DateTime)
    used_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def is_valid(self):
        return self.status == self.STATUS_ACTIVE and self.valid_until > datetime.utcnow()
    
    def use(self, operator_id):
        if self.is_valid():
            self.status = self.STATUS_USED
            self.used_at = datetime.utcnow()
            self.used_by = operator_id
            return True
        return False
    
    def __repr__(self):
        return f'<Voucher {self.voucher_code}>'

class ExpiredItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_id = db.Column(db.Integer, nullable=False)
    item_type = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))
    location = db.Column(db.String(100))
    original_time = db.Column(db.DateTime)
    expired_at = db.Column(db.DateTime, default=datetime.utcnow)
    handler_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    handler_remark = db.Column(db.Text)
    
    def __repr__(self):
        return f'<ExpiredItem {self.id}>'
