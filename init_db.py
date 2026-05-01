from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    db.create_all()
    print('数据库初始化成功')
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@example.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('管理员账户创建成功')
        print('用户名: admin')
        print('密码: admin123')
    
    test_user = User.query.filter_by(username='testuser').first()
    if not test_user:
        test_user = User(
            username='testuser',
            email='testuser@example.com',
            role='user'
        )
        test_user.set_password('123456')
        db.session.add(test_user)
        db.session.commit()
        print('测试用户创建成功')
        print('用户名: testuser')
        print('密码: 123456')
