"""
Test script to simulate image processing and identify the "Failed to fetch" error.
Creates a test session and tries the process API.
"""
import os
import sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'viralgen.settings')

import django
django.setup()

from django.test import RequestFactory, Client
from PIL import Image
import io

def main():
    print("=" * 60)
    print("ViralGen AI - Processing API Test")
    print("=" * 60)
    
    client = Client()
    
    # Step 1: Check if we can create a test session
    print("\n[1] Creating test session...")
    
    # We need to simulate a logged-in user via session
    from accounts.models import UserProfile
    
    # Get or create a test user
    user, created = UserProfile.objects.get_or_create(
        email='test@viralgen.ai',
        defaults={
            'name': 'Test User',
            'google_id': 'test-google-id',
            'is_verified': True,
        }
    )
    print(f"  User: {user.email} (id={user.id}, created={created})")
    
    # Set session
    session = client.session
    session['user_id'] = user.id
    session['user_email'] = user.email
    session['user_name'] = user.name
    session['user_preference'] = user.preference
    session.save()
    
    # Force the session cookie
    client.cookies['sessionid'] = session.session_key
    
    # Step 2: Test the process page loads
    print("\n[2] Testing process page...")
    resp = client.get('/process/')
    print(f"  Status: {resp.status_code}")
    if resp.status_code == 302:
        print(f"  Redirected to: {resp.url}")
        print("  ERROR: Not logged in - session not sticking")
        
        # Try alternate approach
        print("\n  Trying manual session injection...")
        from django.contrib.sessions.backends.db import SessionStore
        s = SessionStore()
        s['user_id'] = user.id
        s['user_email'] = user.email
        s['user_name'] = user.name
        s['user_preference'] = user.preference
        s.create()
        client.cookies['sessionid'] = s.session_key
        
        resp = client.get('/process/')
        print(f"  Status after manual session: {resp.status_code}")
    
    # Step 3: Create a test image and upload
    print("\n[3] Testing process API...")
    test_img = Image.new('RGB', (200, 200), color=(100, 150, 200))
    buf = io.BytesIO()
    test_img.save(buf, format='JPEG')
    buf.seek(0)
    buf.name = 'test_image.jpg'
    
    resp = client.post('/process/api/', {
        'image': buf,
        'auto_enhance': 'true',
        'mode': 'none',
        'category': 'none',
        'creative_mode': 'none',
        'add_watermark': 'false',
        'watermark_opacity': '180',
        'background_template': 'none',
        'platform': 'original',
        'remove_bg': 'false',
        'qr_text': '',
        'export_format': 'PNG',
    })
    
    print(f"  Status: {resp.status_code}")
    print(f"  Content-Type: {resp.get('Content-Type', 'unknown')}")
    
    try:
        data = resp.json()
        print(f"  Response JSON: {data}")
        if data.get('success'):
            print("  ✅ Processing SUCCESSFUL!")
            print(f"  Processed URL: {data.get('processed_url')}")
            print(f"  Quality: {data.get('quality')}")
        else:
            print(f"  ❌ Processing FAILED: {data.get('error')}")
    except Exception as e:
        print(f"  ❌ Could not parse JSON: {e}")
        print(f"  Raw response: {resp.content[:500]}")
    
    # Step 4: Test Supabase data storage
    print("\n[4] Checking Supabase data...")
    from dip.supabase_utils import get_supabase, get_user_history, get_analytics_data
    
    sb = get_supabase()
    if sb:
        print("  Supabase client: OK")
        
        # Check processing_history table
        result = sb.table('processing_history').select('*').limit(5).execute()
        records = result.data or []
        print(f"  processing_history records: {len(records)}")
        for r in records:
            print(f"    - id={r.get('id')}, user={r.get('user_email')}, "
                  f"tool={r.get('tool_used')}, filter={r.get('filter_used')}, "
                  f"created={r.get('created_at')}")
        
        # Check bulk_jobs table
        result = sb.table('bulk_jobs').select('*').limit(5).execute()
        jobs = result.data or []
        print(f"  bulk_jobs records: {len(jobs)}")
        for j in jobs:
            print(f"    - id={j.get('id')}, user_id={j.get('user_id')}, "
                  f"operation={j.get('operation')}, count={j.get('count')}")
        
        # Test saving a record
        print("\n  Testing save to Supabase...")
        from dip.supabase_utils import save_processing_record
        success = save_processing_record(
            user_id=user.id,
            user_email=user.email,
            data={
                'original_filename': 'test_from_script.jpg',
                'processed_filename': 'processed_test.png',
                'filter_used': 'none',
                'tool_used': 'test_script',
                'quality_score': 85,
                'platform': 'original',
                'creative_mode': 'none',
                'category': 'none',
                'features_used': ['auto_enhance'],
            }
        )
        print(f"  Save result: {'✅ SUCCESS' if success else '❌ FAILED'}")
        
        # Verify it was saved
        result = sb.table('processing_history').select('*').eq('tool_used', 'test_script').execute()
        saved = result.data or []
        print(f"  Verified in Supabase: {len(saved)} test records found")
    else:
        print("  ❌ Supabase client not available")
    
    # Step 5: Test other APIs
    print("\n[5] Testing other endpoints...")
    
    # AB Compare
    buf2 = io.BytesIO()
    Image.new('RGB', (200, 200), color=(200, 100, 50)).save(buf2, format='JPEG')
    buf2.seek(0)
    buf2.name = 'test_ab.jpg'
    resp = client.post('/ab-compare/', {'image': buf2})
    print(f"  A/B Compare: Status={resp.status_code}")
    try:
        d = resp.json()
        print(f"    Success: {d.get('success')}")
    except:
        print(f"    Not JSON (probably redirect)")
    
    # Caption API
    buf3 = io.BytesIO()
    Image.new('RGB', (200, 200), color=(50, 200, 100)).save(buf3, format='JPEG')
    buf3.seek(0)
    buf3.name = 'test_caption.jpg'
    resp = client.post('/caption/api/', {'image': buf3})
    print(f"  Caption API: Status={resp.status_code}")
    try:
        d = resp.json()
        print(f"    Success: {d.get('success')}, Mood: {d.get('mood')}")
    except:
        print(f"    Not JSON")
    
    print("\n" + "=" * 60)
    print("Test complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
