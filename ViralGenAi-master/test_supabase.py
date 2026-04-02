"""Final Supabase health check after fixes."""
import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'viralgen.settings'

import django
django.setup()

from dip.supabase_utils import check_supabase_health

health = check_supabase_health()

with open('test_result.txt', 'w') as f:
    f.write("FINAL SUPABASE HEALTH CHECK\n")
    f.write("=" * 40 + "\n")
    f.write(f"Configured : {health['configured']}\n")
    f.write(f"Connected  : {health['connected']}\n")
    f.write(f"Tables OK  : {health['tables_ok']}\n")
    f.write(f"Error      : {health['error']}\n")
    f.write("=" * 40 + "\n")

print("DONE")
