"""
DIP App - Supabase Integration Utility
Handles all Supabase read/write operations for:
- Processing history
- Analytics data
- Bulk job tracking

Replaces the old MongoDB integration (mongo_utils.py).
Gracefully degrades if Supabase is not configured.
"""

import os
from datetime import datetime, timezone, timedelta
from django.conf import settings

# Lazy-init Supabase client
_supabase_client = None
_supabase_available = None  # None = not checked yet


def _is_configured():
    """Check if Supabase credentials are set (not placeholders)."""
    url = getattr(settings, 'SUPABASE_URL', '') or os.getenv('SUPABASE_URL', '')
    key = getattr(settings, 'SUPABASE_KEY', '') or os.getenv('SUPABASE_KEY', '')
    if not url or not key:
        return False
    # Detect placeholder values
    if 'YOUR_PROJECT_REF' in url or 'YOUR_SUPABASE' in key:
        return False
    return True


def get_supabase():
    """Get Supabase client (singleton). Returns None if not configured."""
    global _supabase_client, _supabase_available

    if _supabase_available is False:
        return None

    if _supabase_client is not None:
        return _supabase_client

    if not _is_configured():
        print("[ViralGen] WARNING: Supabase not configured - using offline mode. "
              "Set SUPABASE_URL and SUPABASE_KEY in .env to enable cloud storage.")
        _supabase_available = False
        return None

    try:
        from supabase import create_client
        url = getattr(settings, 'SUPABASE_URL', '') or os.getenv('SUPABASE_URL', '')
        key = getattr(settings, 'SUPABASE_KEY', '') or os.getenv('SUPABASE_KEY', '')
        _supabase_client = create_client(url, key)
        _supabase_available = True
        print("[ViralGen] OK: Supabase connected successfully.")
        return _supabase_client
    except Exception as e:
        print(f"[ViralGen] ERROR: Supabase connection failed: {e}")
        _supabase_available = False
        return None


def check_supabase_health():
    """
    Health check: test if Supabase is reachable and tables exist.
    Returns dict with status info.
    """
    result = {
        'configured': _is_configured(),
        'connected': False,
        'tables_ok': False,
        'error': None,
    }

    if not result['configured']:
        result['error'] = 'SUPABASE_URL and SUPABASE_KEY are not set or contain placeholders.'
        return result

    try:
        sb = get_supabase()
        if sb is None:
            result['error'] = 'Could not create Supabase client.'
            return result

        result['connected'] = True

        # Test processing_history table
        sb.table('processing_history').select('id').limit(1).execute()
        # Test bulk_jobs table
        sb.table('bulk_jobs').select('id').limit(1).execute()
        result['tables_ok'] = True

    except Exception as e:
        result['error'] = str(e)

    return result


def save_processing_record(user_id, user_email, data):
    """Save a processing record to Supabase."""
    try:
        sb = get_supabase()
        if sb is None:
            return False

        record = {
            'user_id': user_id,
            'user_email': user_email,
            'original_filename': data.get('original_filename', ''),
            'processed_filename': data.get('processed_filename', ''),
            'filter_used': data.get('filter_used', 'none'),
            'tool_used': data.get('tool_used', 'single_process'),
            'quality_score': data.get('quality_score', 0),
            'platform': data.get('platform', 'original'),
            'creative_mode': data.get('creative_mode', 'none'),
            'category': data.get('category', 'none'),
            'features_used': data.get('features_used', []),
            'created_at': datetime.now(timezone.utc).isoformat(),
        }
        sb.table('processing_history').insert(record).execute()
        return True
    except Exception as e:
        print(f"[ViralGen] Supabase save error: {e}")
        return False


def get_user_history(user_id, limit=20):
    """Get processing history for a user."""
    try:
        sb = get_supabase()
        if sb is None:
            return []

        response = (
            sb.table('processing_history')
            .select('*')
            .eq('user_id', user_id)
            .order('created_at', desc=True)
            .limit(limit)
            .execute()
        )
        records = response.data or []
        # Remove the auto-generated 'id' field to match old format
        for r in records:
            r.pop('id', None)
        return records
    except Exception as e:
        print(f"[ViralGen] Supabase fetch error: {e}")
        return []


def get_analytics_data(user_id):
    """Get analytics/stats for a user."""
    default = {
        'total': 0, 'filter_stats': [], 'tool_stats': [],
        'daily_stats': [], 'avg_quality': 0
    }
    try:
        sb = get_supabase()
        if sb is None:
            return default

        # Fetch all records for user (for analytics computation)
        response = (
            sb.table('processing_history')
            .select('*')
            .eq('user_id', user_id)
            .execute()
        )
        records = response.data or []

        # Total images processed
        total = len(records)

        # Filter usage counts
        filter_counts = {}
        tool_counts = {}
        quality_scores = []
        seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
        daily_counts = {}

        for r in records:
            # Filter stats
            f = r.get('filter_used', 'none')
            if f and f != 'none':
                filter_counts[f] = filter_counts.get(f, 0) + 1

            # Tool stats
            t = r.get('tool_used', '')
            if t:
                tool_counts[t] = tool_counts.get(t, 0) + 1

            # Quality scores
            qs = r.get('quality_score', 0)
            if qs and qs > 0:
                quality_scores.append(qs)

            # Daily activity (last 7 days)
            created = r.get('created_at', '')
            if created:
                try:
                    if isinstance(created, str):
                        dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    else:
                        dt = created
                    if dt >= seven_days_ago:
                        day_str = dt.strftime('%Y-%m-%d')
                        daily_counts[day_str] = daily_counts.get(day_str, 0) + 1
                except (ValueError, TypeError):
                    pass

        # Format filter stats
        filter_stats = sorted(
            [{'_id': k, 'count': v} for k, v in filter_counts.items()],
            key=lambda x: -x['count']
        )[:8]

        # Format tool stats
        tool_stats = sorted(
            [{'_id': k, 'count': v} for k, v in tool_counts.items()],
            key=lambda x: -x['count']
        )

        # Format daily stats
        daily_stats = sorted(
            [{'_id': k, 'count': v} for k, v in daily_counts.items()],
            key=lambda x: x['_id']
        )

        # Average quality score
        avg_quality = round(sum(quality_scores) / len(quality_scores), 1) if quality_scores else 0

        return {
            'total': total,
            'filter_stats': filter_stats,
            'tool_stats': tool_stats,
            'daily_stats': daily_stats,
            'avg_quality': avg_quality,
        }
    except Exception as e:
        print(f"[ViralGen] Supabase analytics error: {e}")
        return default


def save_user_profile(user_id, name, email):
    """Save/update a user profile to Supabase user_profiles table."""
    try:
        sb = get_supabase()
        if sb is None:
            return False

        profile = {
            'name': name or '',
            'email': email or '',
            'created_at': datetime.now(timezone.utc).isoformat(),
        }
        # Upsert by email so we don't create duplicates
        sb.table('user_profiles').upsert(
            profile, on_conflict='email'
        ).execute()
        print(f"[ViralGen] OK: User profile synced to Supabase for {email}")
        return True
    except Exception as e:
        print(f"[ViralGen] Supabase user profile save error: {e}")
        return False


def save_bulk_job(user_id, filenames, operation):
    """Save a bulk processing job record."""
    try:
        sb = get_supabase()
        if sb is None:
            return None

        job = {
            'user_id': user_id,
            'filenames': filenames,
            'operation': operation,
            'status': 'completed',
            'count': len(filenames),
            'created_at': datetime.now(timezone.utc).isoformat(),
        }
        result = sb.table('bulk_jobs').insert(job).execute()
        if result.data:
            return str(result.data[0].get('id', ''))
        return None
    except Exception as e:
        print(f"[ViralGen] Supabase bulk job error: {e}")
        return None
