import os, sys
os.environ.setdefault('DEV_MODE', '1')
sys.path.insert(0, '/home/claude/minirent/backend')
from app.db import SessionLocal
from app.models import User, Machine, DiscountCode
from app.security import hash_password, seal
db = SessionLocal()
db.add(User(email='boss@minibay.test', password_hash=hash_password('adminpass1'), role='admin', admin_role='owner', lang='zh-CN'))
db.add(Machine(label='TPE-A01', model='Mac mini', chip='M4', cpu=10, gpu=10, memory_gb=16, storage_gb=256, ip='203.0.113.24',
               ssh_user='admin', ssh_password=seal('Mb-8f3K-2q'), uu_code='832 541 907', uu_password=seal('uu-7Qm2'),
               sunlogin_id='1 284 556 790', sunlogin_code=seal('k9x2mq'), status='available'))
db.add(DiscountCode(code='WELCOME10', kind='percent', value=10, per_user=1))
db.commit()
print('ok')
