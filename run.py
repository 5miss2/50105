from app import create_app, db
from app.models import User, LostItem, FoundItem, Match, Claim, Voucher, ExpiredItem
from flask_migrate import Migrate
from datetime import datetime

app = create_app()
migrate = Migrate(app, db)

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'LostItem': LostItem,
        'FoundItem': FoundItem,
        'Match': Match,
        'Claim': Claim,
        'Voucher': Voucher,
        'ExpiredItem': ExpiredItem,
        'datetime': datetime
    }

@app.cli.command()
def init_db():
    db.create_all()
    print('数据库初始化完成')

@app.cli.command()
def create_admin():
    username = input('请输入管理员用户名: ')
    email = input('请输入管理员邮箱: ')
    password = input('请输入管理员密码: ')
    
    admin = User.query.filter_by(username=username).first()
    if admin:
        print(f'用户 {username} 已存在')
        return
    
    admin = User(username=username, email=email, role='admin')
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    print(f'管理员用户 {username} 创建成功')

@app.cli.command()
def seed_data():
    from werkzeug.security import generate_password_hash
    import random
    
    print('开始填充测试数据...')
    
    test_user = User.query.filter_by(username='testuser').first()
    if not test_user:
        test_user = User(
            username='testuser',
            email='testuser@example.com',
            password_hash=generate_password_hash('123456'),
            role='user'
        )
        db.session.add(test_user)
        db.session.commit()
        print('测试用户创建成功')
    
    test_admin = User.query.filter_by(username='admin').first()
    if not test_admin:
        test_admin = User(
            username='admin',
            email='admin@example.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(test_admin)
        db.session.commit()
        print('测试管理员创建成功')
    
    categories = ['电子设备', '证件卡片', '钱包手袋', '衣物配饰', '学习用品', '钥匙', '其他']
    locations = ['图书馆', '教学楼A座', '教学楼B座', '食堂', '宿舍1号楼', '操场', '体育馆', '行政楼', '校门']
    
    lost_titles = [
        '黑色苹果手机', '蓝色书包', '白色钱包', '眼镜一副', '笔记本电脑',
        '身份证一张', '银行卡', '钥匙串', '红色雨伞', '运动耳机'
    ]
    
    found_titles = [
        '捡到黑色手机', '蓝色背包一个', '钱包一个', '近视眼镜', 'MacBook Pro',
        '身份证', '银行卡若干', '钥匙一串', '红色雨伞', 'AirPods耳机'
    ]
    
    descriptions = [
        '黑色外观，有轻微划痕，屏幕贴有钢化膜',
        '蓝色帆布材质，印有学校logo，内部有笔记本和笔',
        '黑色皮质钱包，内有身份证和银行卡若干',
        '黑色边框，近视眼镜，度数约300度',
        '银色MacBook Pro，13英寸，贴有贴纸',
        '姓名：张三，身份证号部分隐藏',
        '工商银行、建设银行银行卡各一张',
        '黑色钥匙串，上面有卡通挂件',
        '红色折叠雨伞，伞骨有轻微损坏',
        '白色无线耳机，充电盒有划痕'
    ]
    
    for i in range(5):
        lost_item = LostItem(
            title=lost_titles[i],
            description=descriptions[i],
            category=random.choice(categories),
            lost_location=random.choice(locations),
            lost_time=datetime.now(),
            contact_info='1380013800' + str(i),
            user_id=test_user.id
        )
        db.session.add(lost_item)
        
        found_item = FoundItem(
            title=found_titles[i],
            description=descriptions[i],
            category=random.choice(categories),
            found_location=random.choice(locations),
            found_time=datetime.now(),
            contact_info='1380013800' + str(i + 5),
            user_id=test_user.id
        )
        db.session.add(found_item)
    
    db.session.commit()
    print('测试数据填充完成')
    print('测试用户: testuser / 123456')
    print('测试管理员: admin / admin123')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
