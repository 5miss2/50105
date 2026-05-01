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
    claims = db.relationship('Claim', backref='claimant', lazy='dynamic')
    vouchers = db.relationship('Voucher', backref='recipient', lazy='dynamic')
    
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
    id = db.Column(db.Integer, primary_key=True)
    lost_item_id = db.Column(db.Integer, db.ForeignKey('lost_item.id'))
    found_item_id = db.Column(db.Integer, db.ForeignKey('found_item.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    claim_type = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    admin_remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    voucher = db.relationship('Voucher', backref='claim', uselist=False)
    
    def __repr__(self):
        return f'<Claim {self.id}>'

class Voucher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    voucher_code = db.Column(db.String(20), unique=True, nullable=False)
    claim_id = db.Column(db.Integer, db.ForeignKey('claim.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_type = db.Column(db.String(20), nullable=False)
    item_title = db.Column(db.String(100), nullable=False)
    valid_until = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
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
