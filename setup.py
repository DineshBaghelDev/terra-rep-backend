"""
Setup and initialization script for TerraRep Backend
Run this after installing dependencies to set up the environment
"""

import os
import sys
from pathlib import Path


def create_directories():
    """Create necessary directories"""
    print("Creating directory structure...")
    
    directories = [
        "data",
        "data/uploads",
        "data/processed",
        "data/evidence",
        "data/emission_factors",
        "logs",
        "tests",
    ]
    
    for directory in directories:
        dir_path = Path(directory)
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Created: {directory}")


def check_dependencies():
    """Check if required dependencies are installed"""
    print("\nChecking dependencies...")
    
    required_packages = [
        ("pandas", "pandas"),
        ("PyPDF2", "PyPDF2"),
        ("PIL", "Pillow"),
        ("google.generativeai", "google-generativeai"),
    ]
    
    missing = []
    
    for import_name, package_name in required_packages:
        try:
            __import__(import_name)
            print(f"  ✓ {package_name}")
        except ImportError:
            print(f"  ✗ {package_name} (missing)")
            missing.append(package_name)
    
    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    return True


def check_env_file():
    """Check if .env file exists"""
    print("\nChecking environment configuration...")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists():
        print("  ⚠ .env file not found")
        
        if env_example.exists():
            print(f"  → Copy {env_example} to .env and fill in your API key")
        else:
            print("  → Create .env file with GEMINI_API_KEY=your_key_here")
        
        return False
    else:
        print("  ✓ .env file found")
        
        # Check if API key is set
        with open(env_file) as f:
            content = f.read()
            if "GEMINI_API_KEY=" in content and "your_gemini_api_key_here" not in content:
                print("  ✓ GEMINI_API_KEY appears to be configured")
                return True
            else:
                print("  ⚠ GEMINI_API_KEY not configured in .env")
                return False


def check_poppler():
    """Check if poppler is installed (for PDF processing)"""
    print("\nChecking Poppler installation...")
    
    try:
        import subprocess
        result = subprocess.run(
            ['pdftoppm', '-v'],
            capture_output=True,
            text=True,
            timeout=5
        )
        print("  ✓ Poppler is installed")
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("  ⚠ Poppler not found (optional but recommended)")
        print("    Windows: Download from https://github.com/oschwartz10612/poppler-windows/releases/")
        print("    Linux: sudo apt-get install poppler-utils")
        print("    macOS: brew install poppler")
        print("    Note: PyMuPDF will be used as fallback")
        return False


def create_test_csv():
    """Create a sample CSV template for testing"""
    print("\nCreating sample CSV template...")
    
    csv_content = """activity_type,quantity,unit,date,region_state,region_city,supplier_name,notes
electricity,1500,kWh,2026-01-15,Maharashtra,Mumbai,BEST Power,Office consumption
diesel,250,litre,2026-01-20,Karnataka,Bangalore,Shell,Fleet vehicles
freight,3500,km,2026-01-25,Tamil Nadu,Chennai,BlueDart,Product delivery
natural_gas,1000,m³,2026-01-22,Delhi,New Delhi,IGL,Factory heating
"""
    
    sample_file = Path("data/sample_activities.csv")
    with open(sample_file, 'w') as f:
        f.write(csv_content)
    
    print(f"  ✓ Created sample CSV: {sample_file}")


def print_next_steps():
    """Print next steps for user"""
    print("\n" + "="*80)
    print("SETUP COMPLETE!")
    print("="*80)
    
    print("\nNext Steps:")
    print("\n1. Configure your Gemini API key:")
    print("   - Edit .env file and add your GEMINI_API_KEY")
    print("   - Get key from: https://makersuite.google.com/app/apikey")
    
    print("\n2. Test the ingestion pipeline:")
    print("   python ingestion.py data/sample_activities.csv")
    
    print("\n3. Try the extractors individually:")
    print("   python extractors/csv_handler.py --template my_template.csv")
    print("   python classifiers/document_classifier.py <document.pdf>")
    
    print("\n4. Read the documentation:")
    print("   See README.md for detailed usage and API reference")
    
    print("\n" + "="*80)


def main():
    """Main setup function"""
    print("="*80)
    print("TerraRep Backend - Setup Script")
    print("="*80)
    
    # Run setup steps
    create_directories()
    deps_ok = check_dependencies()
    env_ok = check_env_file()
    check_poppler()
    create_test_csv()
    
    # Print status
    print("\n" + "="*80)
    print("SETUP STATUS")
    print("="*80)
    print(f"Dependencies: {'✓ OK' if deps_ok else '✗ Missing'}")
    print(f"Environment:  {'✓ OK' if env_ok else '⚠ Needs configuration'}")
    
    # Print next steps
    print_next_steps()
    
    return 0 if (deps_ok and env_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
