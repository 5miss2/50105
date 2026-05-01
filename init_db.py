from app import create_app, db
from app.models import User, LostItem, FoundItem, Match, Claim, ClaimHistory, Voucher, ExpiredItem
from datetime import datetime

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
    
    print('')
    print('=== 认领审核功能改进说明 ===')
    print('')
    print('新增状态：')
    print('  - pending: 待审核')
    print('  - reviewing: 审核中')
    print('  - need_info: 需补充信息')
    print('  - approved: 已批准')
    print('  - rejected: 已拒绝')
    print('  - cancelled: 已取消')
    print('  - superseded: 已失效（因其他申请被批准）')
    print('')
    print('新增功能：')
    print('  1. 防止用户对自己发布的物品进行认领')
    print('  2. 防止用户对同一物品重复申请认领')
    print('  3. 拒绝/要求补充信息时必须填写原因')
    print('  4. 批准后自动将其他相关申请标记为失效')
    print('  5. 完整的审核历史记录')
    print('  6. 审核人、审核时间记录')
    print('  7. 凭证码唯一性保证')
