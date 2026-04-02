"""Show all data stored in Supabase tables."""
import os, sys, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'viralgen.settings')
import django; django.setup()

from dip.supabase_utils import get_supabase

sb = get_supabase()
if not sb:
    print("ERROR: Supabase not connected")
    sys.exit(1)

print("=" * 70)
print("  SUPABASE DATA STORAGE - ViralGen AI")
print("=" * 70)

# 1. Processing History
print("\n" + "-" * 70)
print("  TABLE: processing_history")
print("  URL: https://supabase.com/dashboard -> Table Editor -> processing_history")
print("-" * 70)
r1 = sb.table('processing_history').select('*').order('created_at', desc=True).limit(20).execute()
records = r1.data or []
print(f"  Records found: {len(records)}")
if records:
    for i, r in enumerate(records):
        print(f"\n  --- Record {i+1} ---")
        print(f"    id:                 {r.get('id')}")
        print(f"    user_id:            {r.get('user_id')}")
        print(f"    user_email:         {r.get('user_email')}")
        print(f"    original_filename:  {r.get('original_filename')}")
        print(f"    processed_filename: {r.get('processed_filename')}")
        print(f"    filter_used:        {r.get('filter_used')}")
        print(f"    tool_used:          {r.get('tool_used')}")
        print(f"    quality_score:      {r.get('quality_score')}")
        print(f"    platform:           {r.get('platform')}")
        print(f"    creative_mode:      {r.get('creative_mode')}")
        print(f"    category:           {r.get('category')}")
        print(f"    features_used:      {r.get('features_used')}")
        print(f"    created_at:         {r.get('created_at')}")
else:
    print("  (No records yet - process an image to create records)")

# 2. Bulk Jobs
print("\n" + "-" * 70)
print("  TABLE: bulk_jobs")
print("  URL: https://supabase.com/dashboard -> Table Editor -> bulk_jobs")
print("-" * 70)
r2 = sb.table('bulk_jobs').select('*').order('created_at', desc=True).limit(20).execute()
jobs = r2.data or []
print(f"  Records found: {len(jobs)}")
if jobs:
    for i, j in enumerate(jobs):
        print(f"\n  --- Job {i+1} ---")
        print(f"    id:         {j.get('id')}")
        print(f"    user_id:    {j.get('user_id')}")
        print(f"    filenames:  {j.get('filenames')}")
        print(f"    operation:  {j.get('operation')}")
        print(f"    status:     {j.get('status')}")
        print(f"    count:      {j.get('count')}")
        print(f"    created_at: {j.get('created_at')}")
else:
    print("  (No bulk jobs yet - use Bulk Process to create records)")

# 3. Django SQLite (local)
print("\n" + "-" * 70)
print("  LOCAL DATABASE: db.sqlite3 (Django internal)")
print("-" * 70)
from accounts.models import UserProfile
users = UserProfile.objects.all()
print(f"  UserProfile records: {users.count()}")
for u in users:
    print(f"    - id={u.id}, name={u.name}, email={u.email}, preference={u.preference}")

print("\n" + "=" * 70)
print("  SUMMARY: Where data is stored")
print("=" * 70)
print("""
  SUPABASE (Cloud PostgreSQL):
    - processing_history  -> Every image processing record
    - bulk_jobs           -> Every bulk processing job

  SQLITE (Local db.sqlite3):
    - accounts_userprofile -> User accounts (Google OAuth)
    - django_session       -> Login sessions
    
  LOCAL FILESYSTEM (media/ folder):
    - media/uploads/       -> Original uploaded images
    - media/processed/     -> Processed output images
""")
print("  Supabase Dashboard URL:")
print("  https://supabase.com/dashboard/project/ksmaxsrmdehrcgjjmgsb/editor")
print("=" * 70)
