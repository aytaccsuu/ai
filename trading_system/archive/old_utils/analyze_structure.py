"""
Analyze code structure and find duplicates
"""
import os
from pathlib import Path
from datetime import datetime

def analyze_files():
    root = Path("C:/Users/HP/Desktop/ai/trading_system")

    # Categorize files
    categories = {
        'main_files': [],
        'test_files': [],
        'integration_files': [],
        'ai_engines': [],
        'data_layer': [],
        'monitoring': [],
        'utility': [],
        'old_versions': []
    }

    for py_file in root.rglob("*.py"):
        if '__pycache__' in str(py_file):
            continue

        rel_path = py_file.relative_to(root)
        file_info = {
            'path': str(rel_path),
            'size': py_file.stat().st_size,
            'modified': datetime.fromtimestamp(py_file.stat().st_mtime)
        }

        name = py_file.name.lower()

        # Categorize
        if name.startswith('main'):
            categories['main_files'].append(file_info)
        elif name.startswith('test'):
            categories['test_files'].append(file_info)
        elif 'integrate' in name or 'launch' in name:
            categories['integration_files'].append(file_info)
        elif 'ai_engine' in str(rel_path):
            categories['ai_engines'].append(file_info)
        elif 'data_layer' in str(rel_path):
            categories['data_layer'].append(file_info)
        elif 'monitoring' in str(rel_path) or 'dashboard' in name:
            categories['monitoring'].append(file_info)
        elif any(x in name for x in ['old', 'backup', 'temp', 'fix', 'generate']):
            categories['old_versions'].append(file_info)
        else:
            categories['utility'].append(file_info)

    # Print analysis
    print("="*80)
    print("CODE STRUCTURE ANALYSIS")
    print("="*80)

    for category, files in categories.items():
        if files:
            print(f"\n{category.upper().replace('_', ' ')} ({len(files)} files):")
            for f in sorted(files, key=lambda x: x['modified'], reverse=True):
                print(f"  {f['path']:50s} {f['size']:>8,} bytes  {f['modified'].strftime('%Y-%m-%d %H:%M')}")

    # Identify duplicates/similar files
    print("\n" + "="*80)
    print("POTENTIAL DUPLICATES/OLD VERSIONS:")
    print("="*80)

    # Main files comparison
    main_files = categories['main_files']
    if len(main_files) > 1:
        print("\n[MAIN FILES] - Keep only the latest/correct one:")
        for f in sorted(main_files, key=lambda x: x['modified'], reverse=True):
            print(f"  {f['path']:50s} (modified: {f['modified'].strftime('%Y-%m-%d %H:%M')})")

    # Integration files
    if categories['integration_files']:
        print("\n[INTEGRATION FILES] - Probably old versions:")
        for f in sorted(categories['integration_files'], key=lambda x: x['modified'], reverse=True):
            print(f"  {f['path']:50s}")

    # Old versions
    if categories['old_versions']:
        print("\n[OLD/TEMP FILES] - Safe to delete:")
        for f in categories['old_versions']:
            print(f"  {f['path']:50s}")

    # Monitoring duplicates
    monitoring = categories['monitoring']
    if len(monitoring) > 1:
        print("\n[MONITORING] - Multiple dashboards:")
        for f in sorted(monitoring, key=lambda x: x['modified'], reverse=True):
            print(f"  {f['path']:50s} (modified: {f['modified'].strftime('%Y-%m-%d %H:%M')})")

    print("\n" + "="*80)
    print(f"TOTAL FILES: {sum(len(files) for files in categories.values())}")
    print("="*80)

if __name__ == "__main__":
    analyze_files()
