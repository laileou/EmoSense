"""重建数据库 - 停止 runserver 后执行此脚本"""
import os
import subprocess
import sys

# 1. 删除旧数据库和迁移
for f in ['db.sqlite3', 'app/migrations/0001_initial.py']:
    if os.path.exists(f):
        os.remove(f)
        print(f"已删除: {f}")

# 2. 重新生成迁移并应用
subprocess.run([sys.executable, 'manage.py', 'makemigrations', 'app'])
subprocess.run([sys.executable, 'manage.py', 'migrate'])

print("\n数据库重建完成!")
