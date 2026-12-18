import re
import os
import asyncio
import logging
import httpx
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import Field, field_validator, EmailStr
from pymongo.errors import DuplicateKeyError
from config import db, Input, Payload, uid, now, APP_MODE, IS_DEMO
from security import sandbox, rate_limit, digest, client_ip
from seed import SETTINGS
from storage import get_object, APP_NAME
from jobs import enqueue_email
from whatsapp import send_whatsapp_template

router = APIRouter()
NOTIFY_FIELDS = ('smtp_app_password', 'smtp_username', 'notify_email', 'notify_enabled', 'smtp_host', 'smtp_port',
                 'wa_enabled', 'wa_phone_number_id', 'wa_access_token', 'wa_template_name', 'wa_template_language', 'wa_recipient', 'wa_api_version')
SERVICES = ['Speech Therapy', 'Occupational Therapy', 'ABA Therapy', 'Sensory Integration Therapy', 'Yoga Therapy', 'Neurodevelopmental Therapy', 'Remedial Therapy', 'Music & Play Therapy',
            'Home Tutor (Special Educator)', 'Therapy Home Visit', 'Indoor Sports', 'I am not sure']


class EnquiryInput(Input):
    guardian_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=8, max_length=25)
    email: EmailStr | None = None
    service: str
    contact_time: Literal['Morning', 'Afternoon', 'Evening', 'Any time'] = 'Any time'
    contact_preference: Literal['Phone', 'Email'] = 'Phone'
    consent: bool
    source: str = Field(default='Website', max_length=100)
    country: str = Field(default='India', max_length=80)

    @field_validator('phone')
    @classmethod
    def phone_number(cls, value):
        compact = re.sub(r'[\s()-]', '', value)
        if not re.fullmatch(r'\+[1-9]\d{7,14}', compact):
            raise ValueError('Include a valid country code, for example +91.')
        return compact

    @field_validator('service')
    @classmethod
    def service_name(cls, value):
        # The full check happens in the endpoint, because the admin can add therapies from the CMS.
        if not value or len(value) > 120:
            raise ValueError('Choose a listed interest.')
        return value


@router.get('/public/settings', response_model=Payload)
async def settings(space=Depends(sandbox)):
    record = await db.settings.find_one({'org_id': space['org_id']}, {'_id': 0, 'org_id': 0, **{f: 0 for f in NOTIFY_FIELDS}})
    return {**(record or SETTINGS), 'app_mode': APP_MODE}


@router.get('/public/media/{path:path}')
async def media(path: str, space=Depends(sandbox)):
    if not path.startswith(APP_NAME + '/'):
        raise HTTPException(404, 'Not found.')
    settings_doc = await db.settings.find_one({'org_id': space['org_id']}, {'_id': 0}) or {}
    # Everything the admin publishes (site images, CMS images) lives under <app>/<org>/public/.
    # Private files (practice videos, documents, attachments, backups) use other prefixes and are never served here.
    allowed = set(settings_doc.get('hero_images', []))
    allowed.update(value for value in [settings_doc.get('director_photo'), settings_doc.get('team_photo')] if value)
    allowed.update(member.get('photo') for member in settings_doc.get('team', []) if member.get('photo'))
    allowed.update((settings_doc.get('therapy_images') or {}).values())
    if path not in allowed and not (path.startswith(f"{APP_NAME}/{space['org_id']}/public/") and '..' not in path):
        raise HTTPException(404, 'Not found.')
    try:
        data, content_type = get_object(path)
    except Exception:
        raise HTTPException(404, 'Not found.')
    return Response(content=data, media_type=content_type, headers={'Cache-Control': 'public, max-age=86400'})


async def _fetch_google_reviews(key: str):
    place_id = os.environ.get('GOOGLE_PLACES_PLACE_ID', '').strip()
    query = os.environ.get('GOOGLE_PLACES_QUERY', '').strip()
    maps_url = os.environ.get('GOOGLE_MAPS_URL', '').strip()
    async with httpx.AsyncClient(timeout=10.0) as http:
        if not place_id:
            if not query:
                return {'configured': True, 'reviews': [], 'googleMapsUri': maps_url}
            search = await http.post('https://places.googleapis.com/v1/places:searchText',
                                     headers={'Content-Type': 'application/json', 'X-Goog-Api-Key': key,
                                              'X-Goog-FieldMask': 'places.id'},
                                     json={'textQuery': query, 'pageSize': 1})
            search.raise_for_status()
            places = search.json().get('places', [])
            if not places:
                return {'configured': True, 'reviews': [], 'googleMapsUri': maps_url}
            place_id = places[0]['id']
        detail = await http.get(f'https://places.googleapis.com/v1/places/{place_id}',
                                headers={'X-Goog-Api-Key': key,
                                         'X-Goog-FieldMask': 'id,displayName,rating,userRatingCount,googleMapsUri,reviews'},
                                params={'languageCode': 'en'})
        detail.raise_for_status()
        p = detail.json()
    reviews = [{'rating': rv.get('rating'),
                'text': (rv.get('text') or {}).get('text'),
                'author': (rv.get('authorAttribution') or {}).get('displayName'),
                'authorUri': (rv.get('authorAttribution') or {}).get('uri'),
                'authorPhoto': (rv.get('authorAttribution') or {}).get('photoUri'),
                'relativeTime': rv.get('relativePublishTimeDescription'),
                'publishTime': rv.get('publishTime')}
               for rv in p.get('reviews', [])]
    return {'configured': True, 'rating': p.get('rating'), 'total': p.get('userRatingCount'),
            'name': (p.get('displayName') or {}).get('text'),
            'googleMapsUri': p.get('googleMapsUri') or maps_url, 'reviews': reviews}


@router.get('/public/reviews', response_model=Payload)
async def reviews():
    key = os.environ.get('GOOGLE_PLACES_API_KEY', '').strip()
    maps_url = os.environ.get('GOOGLE_MAPS_URL', '').strip()
    if not key:
        return {'configured': False, 'reviews': [], 'googleMapsUri': maps_url}
    ts = datetime.now(timezone.utc)
    cached = await db.review_cache.find_one({'_id': 'google'})
    if cached:
        fetched = cached['fetched_at']
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        if (ts - fetched).total_seconds() < 21600:
            return cached['data']
    try:
        data = await _fetch_google_reviews(key)
    except Exception:
        if cached:
            return cached['data']
        return {'configured': True, 'error': True, 'reviews': [], 'googleMapsUri': maps_url}
    await db.review_cache.replace_one({'_id': 'google'}, {'_id': 'google', 'data': data, 'fetched_at': ts}, upsert=True)
    return data


async def _notify_new_enquiry(org_id, record, data):
    s = await db.settings.find_one({'org_id': org_id})
    if not s:
        return
    # Alerts go to the inbox chosen in Settings, or the center's own email (moonlightneurocare@gmail.com) if none is set.
    to_email = s.get('notify_email') or s.get('email')
    if s.get('notify_enabled') and s.get('smtp_username') and s.get('smtp_app_password') and to_email:
        site = os.environ.get('PUBLIC_SITE_URL', 'https://moonlightneurocare.com').rstrip('/')
        subject = f"New enquiry · {data.guardian_name} · {data.service}"
        body = (
            "A new assessment enquiry was submitted on the Moonlight website.\n\n"
            f"Reference: {record['reference']}\n"
            f"Name: {data.guardian_name}\n"
            f"Phone: {data.phone}\n"
            f"Email: {data.email or '(not provided)'}\n"
            f"Interest: {data.service}\n"
            f"Preferred contact: {data.contact_preference} · {data.contact_time}\n"
            f"Source: {data.source}\n\n"
            f"Open it in the admin panel: {site}/portal/admin/enquiries\n"
        )
        try:
            # The durable email queue retries up to 3 times if Gmail is briefly unavailable.
            job = await enqueue_email(org_id, to_email, subject, body, f"enquiry-alert:{record['id']}",
                                      meta={'enquiry_id': record['id'], 'reply_to': data.email or ''})
            status = 'Queued'
        except Exception:
            logging.getLogger('emailer').exception('Enquiry alert could not be queued')
            job, status = {}, 'Failed'
        await db.enquiries.update_one({'org_id': org_id, 'id': record['id']},
                                      {'$set': {'notification.status': status, 'notification.job_id': job.get('id', '')}})
    else:
        # Shown on the enquiry in Admin so it is clear why no email arrived.
        reason = 'Email alerts off in Settings' if (s.get('smtp_username') and s.get('smtp_app_password')) else 'Email not set up in Settings'
        await db.enquiries.update_one({'org_id': org_id, 'id': record['id']}, {'$set': {'notification.status': reason}})
    if s.get('wa_enabled') and s.get('wa_phone_number_id') and s.get('wa_access_token') and s.get('wa_template_name') and s.get('wa_recipient'):
        try:
            await send_whatsapp_template(s, [data.guardian_name, data.phone, data.service])
        except Exception:
            logging.getLogger('whatsapp').exception('Enquiry WhatsApp alert failed')


@router.post('/enquiries', response_model=Payload, status_code=201)
async def enquiry(data: EnquiryInput, request: Request, space=Depends(sandbox), idempotency_key: str = Header(..., max_length=80)):
    if not data.consent:
        raise HTTPException(422, 'Please consent to being contacted about this request.')
    content = await db.site_content.find_one({'org_id': space['org_id']}, {'_id': 0, 'collections.therapies': 1}) or {}
    cms_titles = {str(t.get('title', '')) for t in (content.get('collections') or {}).get('therapies') or []}
    if data.service not in set(SERVICES) | cms_titles:
        raise HTTPException(422, 'Choose a listed interest.')
    if data.contact_preference == 'Email' and not data.email:
        raise HTTPException(422, 'An email address is needed for email contact.')
    if len(idempotency_key) < 16:
        raise HTTPException(422, 'A valid request identifier is required.')
    fingerprint = digest(data.model_dump_json())
    existing = await db.enquiries.find_one({'org_id': space['org_id'], 'idempotency_key': idempotency_key}, {'_id': 0})
    if existing:
        if existing['fingerprint'] != fingerprint:
            raise HTTPException(409, 'This request identifier was already used. Start a new request.')
        return {'id': existing['id'], 'reference': existing['reference'], 'status': 'Request received', 'duplicate': True}
    # Per visitor, not per center: one noisy client must not block every family's enquiry.
    await rate_limit('enquiry:' + space['org_id'] + ':' + digest(client_ip(request)), 10)
    record_id = uid()
    # Enquiry + one admissions task + outbox intent commit atomically in ONE Mongo document.
    record = {**data.model_dump(), 'id': record_id, 'org_id': space['org_id'], 'idempotency_key': idempotency_key,
              'fingerprint': fingerprint, 'reference': 'MN-' + record_id[:8].upper(), 'stage': 'New', 'version': 1,
              'created_at': now(), 'consent_record': {'version': 'contact-v1', 'scope': 'Assessment enquiry contact only', 'signed_at': now(), 'signer': data.guardian_name},
              'task': {'id': uid(), 'title': 'Review assessment enquiry', 'status': 'Open'},
              'notification': {'id': uid(), 'channel': data.contact_preference, 'status': 'Not Configured', 'retryable': True, 'attempts': 0}, 'synthetic_environment': IS_DEMO}
    try:
        await db.enquiries.insert_one(record.copy())
    except DuplicateKeyError:
        existing = await db.enquiries.find_one({'org_id': space['org_id'], 'idempotency_key': idempotency_key}, {'_id': 0})
        if existing['fingerprint'] != fingerprint:
            raise HTTPException(409, 'Request identifier conflict.')
        return {'id': existing['id'], 'reference': existing['reference'], 'status': 'Request received', 'duplicate': True}
    asyncio.create_task(_notify_new_enquiry(space['org_id'], record, data))
    return {'id': record_id, 'reference': record['reference'], 'status': 'Request received', 'duplicate': False}