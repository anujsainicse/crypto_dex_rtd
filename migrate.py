#!/usr/bin/env python3
"""
Migration script to update from old main.py to new structure
"""

import os
import shutil
from pathlib import Path

def backup_old_main():
    """Backup the old main.py file"""
    if Path("main.py").exists():
        backup_path = "main_backup.py"
        counter = 1
        while Path(backup_path).exists():
            backup_path = f"main_backup_{counter}.py"
            counter += 1
        
        shutil.copy2("main.py", backup_path)
        print(f"✅ Backed up main.py to {backup_path}")
        return backup_path
    return None

def create_env_file():
    """Create .env file from template if it doesn't exist"""
    if not Path(".env").exists() and Path(".env.example").exists():
        shutil.copy2(".env.example", ".env")
        print("✅ Created .env file from .env.example")
        print("⚠️  Please update .env with your actual API key!")
        return True
    elif not Path(".env").exists():
        print("⚠️  No .env file found. Please create one from .env.example")
        return False
    else:
        print("✅ .env file already exists")
        return True

def replace_main_file():
    """Replace old main.py with new one"""
    if Path("main_new.py").exists():
        if Path("main.py").exists():
            os.remove("main.py")
        shutil.move("main_new.py", "main.py")
        print("✅ Replaced main.py with refactored version")
        return True
    else:
        print("❌ main_new.py not found")
        return False

def check_dependencies():
    """Check if new dependencies need to be installed"""
    print("\n📦 Please install new dependencies:")
    print("   pip install -r requirements.txt")
    print("\nNew dependencies added:")
    print("   - python-dotenv (for environment variables)")
    print("   - slowapi (for rate limiting)")
    print("   - pydantic (for data validation)")

def main():
    print("🚀 DEX Price Fetcher Migration Script")
    print("=" * 40)
    
    # Step 1: Backup old main.py
    backup_path = backup_old_main()
    
    # Step 2: Create .env file
    env_created = create_env_file()
    
    # Step 3: Replace main.py
    main_replaced = replace_main_file()
    
    # Step 4: Check dependencies
    check_dependencies()
    
    print("\n" + "=" * 40)
    print("📝 Migration Summary:")
    
    if backup_path:
        print(f"   ✅ Old main.py backed up to {backup_path}")
    
    if env_created:
        print("   ✅ Environment configuration ready")
    else:
        print("   ⚠️  Need to configure .env file")
    
    if main_replaced:
        print("   ✅ Code refactored and updated")
    
    print("\n🎯 Next Steps:")
    print("1. Update .env file with your Graph API key")
    print("2. Install new dependencies: pip install -r requirements.txt")
    print("3. Test the application: python main.py")
    print("4. Update frontend if needed")
    
    print("\n✨ Migration complete!")

if __name__ == "__main__":
    main()