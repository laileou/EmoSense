"""
环境检查脚本 - 验证开发环境配置
使用: python check_env.py
"""

import os
import sys
from pathlib import Path

# 颜色输出
class Color:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_success(msg):
    print(f"{Color.GREEN}✓ {msg}{Color.RESET}")

def print_error(msg):
    print(f"{Color.RED}✗ {msg}{Color.RESET}")

def print_warning(msg):
    print(f"{Color.YELLOW}⚠ {msg}{Color.RESET}")

def print_info(msg):
    print(f"{Color.BLUE}ℹ {msg}{Color.RESET}")

def main():
    print(f"\n{Color.BLUE}{'='*60}")
    print("🔍 环境检查")
    print(f"{'='*60}{Color.RESET}\n")
    
    backend_dir = Path(__file__).parent
    
    # 1. 检查 .env 文件
    env_file = backend_dir / '.env'
    if env_file.exists():
        print_success(".env 文件已存在")
        
        # 读取并检查配置
        with open(env_file) as f:
            env_content = f.read()
        
        use_mock = 'USE_MOCK_MODEL=true' in env_content
        has_llm_key = 'LLM_API_KEY=sk-' in env_content
        
        if use_mock:
            print_success("✅ 启用 Mock 模型（完全离线开发）")
        else:
            print_warning("使用真实模型（需要连接 AutoDL 服务）")
        
        if has_llm_key:
            print_success("LLM API Key 已配置")
        else:
            print_info("LLM 未配置 → 使用 Fallback 规则回复")
    else:
        print_error(".env 文件不存在！")
        print_info("运行: cp .env.dev .env")
        return False
    
    # 2. 检查虚拟环境
    venv_dir = backend_dir / 'venv'
    if venv_dir.exists():
        print_success("虚拟环境已创建")
    else:
        print_warning("虚拟环境不存在，运行: python -m venv venv")
    
    # 3. 检查 requirements.txt
    requirements_file = backend_dir / 'requirements.txt'
    if requirements_file.exists():
        print_success("requirements.txt 存在")
    else:
        print_error("requirements.txt 不存在")
        return False
    
    # 4. 检查 Django 配置
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
        import django
        django.setup()
        
        from django.conf import settings
        
        if settings.USE_MOCK_MODEL:
            print_success("Mock 模型已启用 ✅")
        else:
            print_warning("Mock 模型已禁用")
        
        # 检查数据库
        if settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3':
            db_path = settings.DATABASES['default']['NAME']
            if Path(db_path).exists():
                print_success(f"数据库已初始化: {db_path}")
            else:
                print_warning("数据库未初始化，运行: python manage.py migrate")
        
        print_success("Django 配置正常")
        
    except Exception as e:
        print_error(f"Django 检查失败: {e}")
        return False
    
    # 5. 检查关键模块
    try:
        from app.mock_client import MockAutoMLClient
        print_success("Mock 客户端模块可用")
    except Exception as e:
        print_error(f"Mock 客户端导入失败: {e}")
        return False
    
    try:
        from app.agent import agent
        print_success("Agent 模块可用")
    except Exception as e:
        print_error(f"Agent 导入失败: {e}")
        return False
    
    print(f"\n{Color.GREEN}{'='*60}")
    print("✅ 环境检查完成！可以开始开发了")
    print(f"{'='*60}{Color.RESET}\n")
    
    print("🚀 快速启动:\n")
    print("  1. 后端: python manage.py runserver")
    print("  2. 前端: cd ../frontend && npm run dev")
    print(f"\n  🌐 访问 http://localhost:5173\n")
    
    return True

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print_error(f"检查失败: {e}")
        sys.exit(1)
