#!/usr/bin/env python3
"""
Notification Service Status & Diagnostic Tool
"""

import sys
import os
import subprocess
import importlib
import traceback
from pathlib import Path

def check_python_version():
    """Check Python version"""
    print("🐍 Python Version Check")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} (supported)")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} (requires Python 3.8+)")
        return False

def check_dependencies():
    """Check if required dependencies are installed"""
    print("\n📦 Dependencies Check")
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'sqlalchemy',
        'psycopg2',
        'alembic',
        'pydantic',
        'httpx',
        'redis',
        'jinja2',
        'twilio',
        'jose',
        'yaml'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'psycopg2':
                importlib.import_module('psycopg2')
            elif package == 'jose':
                importlib.import_module('jose')
            elif package == 'yaml':
                importlib.import_module('yaml')
            else:
                importlib.import_module(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - not installed")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("✅ All dependencies installed")
        return True

def check_environment_variables():
    """Check environment variables"""
    print("\n🔧 Environment Variables Check")
    
    required_vars = {
        'DATABASE_URL': 'postgresql://admin:admin123@localhost:5432/payment_gateway',
        'SERVICE_PORT': '8004',
        'SERVICE_NAME': 'notification-service'
    }
    
    optional_vars = {
        'REDIS_URL': 'redis://localhost:6379',
        'SMTP_SERVER': 'smtp.gmail.com',
        'SMTP_USERNAME': 'your-email@gmail.com',
        'JWT_SECRET': 'your-jwt-secret'
    }
    
    all_good = True
    
    for var, default in required_vars.items():
        value = os.getenv(var, default)
        if value == default and var not in os.environ:
            print(f"⚠️  {var} - using default: {default}")
        else:
            print(f"✅ {var} - configured")
    
    for var, default in optional_vars.items():
        value = os.getenv(var)
        if value:
            print(f"✅ {var} - configured")
        else:
            print(f"⚠️  {var} - not set (optional)")
    
    return True

def check_file_structure():
    """Check if all required files exist"""
    print("\n📁 File Structure Check")
    
    required_files = [
        'app/main.py',
        'app/core/config.py',
        'app/core/database.py',
        'app/models/notification.py',
        'app/models/template.py',
        'app/models/queue.py',
        'app/services/notification_service.py',
        'app/services/email_service.py',
        'app/services/sms_service.py',
        'app/api/v1/notifications.py',
        'requirements.txt',
        'config.yaml',
        '.env'
    ]
    
    optional_files = [
        'Dockerfile',
        'docker-compose.yml',
        'docker-compose.dev.yml',
        'alembic.ini',
        'start.sh'
    ]
    
    all_good = True
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - missing")
            all_good = False
    
    for file_path in optional_files:
        if Path(file_path).exists():
            print(f"✅ {file_path} (optional)")
        else:
            print(f"⚠️  {file_path} - missing (optional)")
    
    return all_good

def check_database_connection():
    """Check database connection"""
    print("\n🗄️  Database Connection Check")
    
    try:
        from app.core.config import settings
        from sqlalchemy import create_engine, text
        
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).fetchone()
            print("✅ Database connection successful")
            return True
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("   Make sure PostgreSQL is running and DATABASE_URL is correct")
        return False

def check_import_errors():
    """Check for import errors in main modules"""
    print("\n🔍 Import Check")
    
    modules_to_check = [
        'app.main',
        'app.core.config',
        'app.core.database',
        'app.models.notification',
        'app.services.notification_service',
        'app.api.v1.notifications'
    ]
    
    all_good = True
    
    for module in modules_to_check:
        try:
            importlib.import_module(module)
            print(f"✅ {module}")
        except Exception as e:
            print(f"❌ {module} - {str(e)}")
            all_good = False
    
    return all_good

def check_service_configuration():
    """Check service configuration"""
    print("\n⚙️  Service Configuration Check")
    
    try:
        from app.core.config import settings
        
        print(f"✅ Service Name: {settings.SERVICE_NAME}")
        print(f"✅ Service Port: {settings.SERVICE_PORT}")
        print(f"✅ Debug Mode: {settings.DEBUG}")
        
        # Check email configuration
        if settings.SMTP_SERVER and settings.SMTP_USERNAME:
            print("✅ Email configuration present")
        else:
            print("⚠️  Email configuration incomplete")
        
        # Check SMS configuration
        if settings.SMS_PROVIDER and settings.TWILIO_ACCOUNT_SID:
            print("✅ SMS configuration present")
        else:
            print("⚠️  SMS configuration incomplete (will use mock)")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def run_diagnostics():
    """Run all diagnostic checks"""
    print("🚀 Notification Service Diagnostics")
    print("=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Environment Variables", check_environment_variables),
        ("File Structure", check_file_structure),
        ("Import Check", check_import_errors),
        ("Service Configuration", check_service_configuration),
        ("Database Connection", check_database_connection),
    ]
    
    results = []
    
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"❌ {check_name} crashed: {e}")
            traceback.print_exc()
            results.append((check_name, False))
    
    print("\n" + "=" * 50)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {check_name}")
        if result:
            passed += 1
    
    print(f"\n📈 Overall Status: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 All checks passed! The notification service should start successfully.")
        print("\nTo start the service:")
        print("  ./start.sh")
        print("  or")
        print("  uvicorn app.main:app --host 0.0.0.0 --port 8004")
        return True
    else:
        print("⚠️  Some checks failed. Please fix the issues above before starting the service.")
        return False

if __name__ == "__main__":
    success = run_diagnostics()
    sys.exit(0 if success else 1)
