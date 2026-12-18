import asyncio
import logging
import re
from datetime import datetime, timezone, timedelta

from pymongo import ReturnDocument

from config import db, now, uid
from emailer import send_email
from vault import decrypt_secret, encrypt_secret


logger = logging.getLogger('notification-worker')


async def enqueue_email(org_id: str, to_email: str, subject: str, body: str, dedupe_key: str, meta: dict | None = None) -> dict:
    existing = await db.notification_jobs.find_one({'org_id': org_id, 'dedupe_key': dedupe_key}, {'_id': 0})
    if existing:
        return existing
    record = {
        'id': uid(), 'org_id': org_id, 'kind': 'email', 'to_email': to_email.lower(),
        'subject': subject, 'body_encrypted': encrypt_secret(body), 'dedupe_key': dedupe_key,
        'status': 'pending', 'attempts': 0, 'next_attempt_at': datetime.now(timezone.utc),
        'created_at': now(), 'updated_at': now(), 'meta': meta or {},
    }
    try:
        await db.notification_jobs.insert_one(record.copy())
    except Exception:
        return await db.notification_jobs.find_one({'org_id': org_id, 'dedupe_key': dedupe_key}, {'_id': 0})
    return record


async def email_ready(org_id: str) -> bool:
    """True when Settings has a sender Gmail and its app password, so emails can actually leave the site."""
    s = await db.settings.find_one({'org_id': org_id}, {'_id': 0, 'smtp_username': 1, 'smtp_app_password': 1}) or {}
    return bool(s.get('smtp_username') and s.get('smtp_app_password'))


async def requeue_unsent(org_id: str, days: int = 3) -> int:
    """After Gmail is set up, send the emails held back in the last few days (invitations, notices).
    Sign-in codes and password-reset links are skipped: they expire within minutes or an hour."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    result = await db.notification_jobs.update_many(
        {'org_id': org_id, 'status': 'not_configured', 'created_at': {'$gte': since},
         'dedupe_key': {'$not': re.compile(r'^(otp|password-reset):')}},
        {'$set': {'status': 'pending', 'attempts': 0, 'next_attempt_at': datetime.now(timezone.utc),
                  'updated_at': now(), 'last_error': ''}})
    return result.modified_count


async def process_email_job(job: dict):
    settings = await db.settings.find_one({'org_id': job['org_id']}, {'_id': 0})
    if not settings or not settings.get('smtp_username') or not settings.get('smtp_app_password'):
        await db.notification_jobs.update_one({'id': job['id']}, {'$set': {'status': 'not_configured', 'updated_at': now(), 'last_error': 'SMTP is not configured.'}})
        return
    meta = job.get('meta') or {}
    try:
        await send_email(settings, job['subject'], decrypt_secret(job['body_encrypted']), reply_to=meta.get('reply_to') or None, to_email=job['to_email'])
        await db.notification_jobs.update_one({'id': job['id']}, {'$set': {'status': 'sent', 'sent_at': now(), 'updated_at': now(), 'last_error': ''}})
        await _mark_enquiry(job, 'Sent')
    except Exception as exc:
        attempts = job.get('attempts', 1)
        status = 'failed' if attempts >= 3 else 'pending'
        next_attempt = datetime.now(timezone.utc) + timedelta(minutes=min(30, attempts * 5))
        await db.notification_jobs.update_one({'id': job['id']}, {'$set': {'status': status, 'next_attempt_at': next_attempt, 'updated_at': now(), 'last_error': type(exc).__name__}})
        await _mark_enquiry(job, 'Failed' if status == 'failed' else 'Retrying')
        logger.warning('Email job failed id=%s error=%s', job['id'], type(exc).__name__)


async def _mark_enquiry(job: dict, status: str):
    """Show the alert result on the enquiry in Admin → Enquiries."""
    enquiry_id = (job.get('meta') or {}).get('enquiry_id')
    if enquiry_id:
        await db.enquiries.update_one({'org_id': job['org_id'], 'id': enquiry_id},
                                      {'$set': {'notification.status': status, 'notification.attempts': job.get('attempts', 1)}})


async def notification_worker():
    while True:
        try:
            job = await db.notification_jobs.find_one_and_update(
                {'status': 'pending', 'next_attempt_at': {'$lte': datetime.now(timezone.utc)}, 'attempts': {'$lt': 3}},
                {'$set': {'status': 'processing', 'updated_at': now()}, '$inc': {'attempts': 1}},
                sort=[('created_at', 1)], return_document=ReturnDocument.AFTER,
            )
            if job:
                await process_email_job(job)
            else:
                await asyncio.sleep(2)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning('Notification worker cycle failed: %s', type(exc).__name__)
            await asyncio.sleep(3)