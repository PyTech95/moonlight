from typing import Literal
from fastapi import APIRouter, Depends, Query, HTTPException, UploadFile, File, Form
from pydantic import Field, EmailStr
import asyncio
import logging
from config import db, Input, Payload, uid, IS_DEMO
from security import principal, ScopedRepo, authorize, audit
from storage import put_object, APP_NAME
from emailer import send_email
from jobs import requeue_unsent
from whatsapp import send_whatsapp_template
from vault import encrypt_secret
import cms
from media_processing import validate_and_normalize_image
import uuid

router = APIRouter()
STAGES = ['New', 'Contacted', 'Assessment Requested', 'Assessment Scheduled', 'Assessed', 'Plan Proposed', 'Enrolled', 'Waitlisted', 'Closed']
THERAPY_SLUGS = {'speech-therapy', 'occupational-therapy', 'aba-therapy', 'sensory-integration-therapy', 'yoga-therapy', 'neurodevelopmental-therapy', 'remedial-therapy', 'music-play-therapy'}


def _sanitize_settings(doc):
    if not doc:
        return doc
    clean = {k: v for k, v in doc.items() if k not in ('smtp_app_password', 'wa_access_token', 'daily_api_key', 'razorpay')}
    clean['smtp_password_set'] = bool(doc.get('smtp_app_password'))
    clean['wa_token_set'] = bool(doc.get('wa_access_token'))
    clean['daily_key_set'] = bool(doc.get('daily_api_key'))
    rp = doc.get('razorpay') or {}
    clean['razorpay_on'] = bool(rp.get('enabled') and rp.get('key_secret'))
    return clean


@router.get('/admin/enquiries', response_model=Payload)
async def enquiries(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), p=Depends(principal)):
    records = await ScopedRepo(p).list('enquiries', 'enquiries:read', offset=offset, limit=limit)
    return {'items': records, 'offset': offset, 'limit': limit}


class StageInput(Input):
    stage: Literal['New', 'Contacted', 'Assessment Requested', 'Assessment Scheduled', 'Assessed', 'Plan Proposed', 'Enrolled', 'Waitlisted', 'Closed']
    version: int = Field(ge=1)


@router.patch('/admin/enquiries/{enquiry_id}', response_model=Payload)
async def update_enquiry(enquiry_id: str, data: StageInput, p=Depends(principal)):
    return await ScopedRepo(p).update('enquiries', 'enquiries:update', enquiry_id, {'stage': data.stage}, data.version)


@router.get('/admin/settings', response_model=Payload)
async def get_settings(p=Depends(principal)):
    await authorize(p, 'settings:read')
    await audit(p, 'settings:read', 'organization')
    return _sanitize_settings(await db.settings.find_one({'org_id': p['org_id']}, {'_id': 0, 'org_id': 0}))


class SettingsInput(Input):
    email: EmailStr
    phone: str = Field(min_length=8, max_length=25)
    secondary_phone: str = Field(min_length=8, max_length=25)
    address: str = Field(min_length=20, max_length=500)
    version: int = Field(ge=1)


@router.patch('/admin/settings', response_model=Payload)
async def update_settings(data: SettingsInput, p=Depends(principal)):
    await authorize(p, 'settings:update')
    changes = data.model_dump(exclude={'version'})
    changes['verification_status'] = 'Pending center verification' if IS_DEMO else 'Published'
    result = await db.settings.update_one({'org_id': p['org_id'], 'version': data.version}, {'$set': changes, '$inc': {'version': 1}})
    if not result.matched_count:
        raise HTTPException(409, 'Settings changed. Refresh before saving.')
    await audit(p, 'settings:update', 'organization')
    cms._notify_change(p['org_id'])
    return await db.settings.find_one({'org_id': p['org_id']}, {'_id': 0, 'org_id': 0})


class NotifyInput(Input):
    notify_enabled: bool
    notify_email: EmailStr
    smtp_username: EmailStr
    smtp_app_password: str = Field(default='', max_length=200)


@router.patch('/admin/notifications', response_model=Payload)
async def update_notifications(data: NotifyInput, p=Depends(principal)):
    await authorize(p, 'settings:update')
    changes = {'notify_enabled': data.notify_enabled, 'notify_email': str(data.notify_email),
               'smtp_username': str(data.smtp_username), 'smtp_host': 'smtp.gmail.com', 'smtp_port': 587}
    pw = data.smtp_app_password.replace(' ', '').strip()
    if pw:
        changes['smtp_app_password'] = encrypt_secret(pw)
    await db.settings.update_one({'org_id': p['org_id']}, {'$set': changes, '$inc': {'version': 1}})
    await audit(p, 'settings:update', 'notifications')
    result = await _return_settings(p['org_id'])
    if result.get('smtp_password_set'):
        # Invitations and notices created while email was not set up go out now.
        result['requeued'] = await requeue_unsent(p['org_id'])
    return result


@router.post('/admin/notifications/test', response_model=Payload)
async def test_notification(p=Depends(principal)):
    await authorize(p, 'settings:update')
    s = await db.settings.find_one({'org_id': p['org_id']})
    if not (s and s.get('smtp_username') and s.get('smtp_app_password') and s.get('notify_email')):
        raise HTTPException(422, 'Add the sender email, app password and recipient first, then save.')
    try:
        await asyncio.wait_for(send_email(s, 'Moonlight · test alert', 'This is a test message confirming your new-enquiry email alerts are set up correctly.'), timeout=12)
    except asyncio.TimeoutError:
        raise HTTPException(400, 'The email server did not respond in time. Check the sender address and app password, then try again.')
    except Exception as exc:
        raise HTTPException(400, f'Could not send the test email. Check the address and app password. ({type(exc).__name__})')
    await audit(p, 'settings:update', 'notifications:test')
    return {'message': 'Test email sent. Check the center inbox.'}


class WhatsappInput(Input):
    wa_enabled: bool
    wa_phone_number_id: str = Field(default='', max_length=60)
    wa_access_token: str = Field(default='', max_length=1000)
    wa_template_name: str = Field(default='', max_length=120)
    wa_template_language: str = Field(default='en_US', max_length=12)
    wa_recipient: str = Field(default='', max_length=25)
    wa_otp_template: str = Field(default='', max_length=120)
    wa_otp_language: str = Field(default='en', max_length=12)


@router.patch('/admin/whatsapp', response_model=Payload)
async def update_whatsapp(data: WhatsappInput, p=Depends(principal)):
    await authorize(p, 'settings:update')
    changes = {'wa_enabled': data.wa_enabled, 'wa_phone_number_id': data.wa_phone_number_id.strip(),
               'wa_template_name': data.wa_template_name.strip(), 'wa_template_language': (data.wa_template_language or 'en_US').strip(),
               'wa_recipient': data.wa_recipient.strip(), 'wa_api_version': 'v26.0',
               'wa_otp_template': data.wa_otp_template.strip(), 'wa_otp_language': (data.wa_otp_language or 'en').strip()}
    token = data.wa_access_token.strip()
    if token:
        changes['wa_access_token'] = encrypt_secret(token)
    await db.settings.update_one({'org_id': p['org_id']}, {'$set': changes, '$inc': {'version': 1}})
    await audit(p, 'settings:update', 'whatsapp')
    return await _return_settings(p['org_id'])


@router.post('/admin/whatsapp/test', response_model=Payload)
async def test_whatsapp(p=Depends(principal)):
    await authorize(p, 'settings:update')
    s = await db.settings.find_one({'org_id': p['org_id']})
    if not (s and s.get('wa_phone_number_id') and s.get('wa_access_token') and s.get('wa_template_name') and s.get('wa_recipient')):
        raise HTTPException(422, 'Add the Phone Number ID, access token, template name and recipient first, then save.')
    try:
        await asyncio.wait_for(send_whatsapp_template(s, ['Test Family', '+910000000000', 'Test enquiry']), timeout=12)
    except asyncio.TimeoutError:
        raise HTTPException(400, 'WhatsApp did not respond in time. Check the token and Phone Number ID.')
    except Exception as exc:
        raise HTTPException(400, f'Could not send the WhatsApp test. Check the IDs, token and that the template is approved with 3 body variables. ({type(exc).__name__})')
    await audit(p, 'settings:update', 'whatsapp:test')
    return {'message': 'Test WhatsApp message sent. Check the center phone.'}


class VideoInput(Input):
    daily_domain: str = Field(default='', max_length=120)
    daily_api_key: str = Field(default='', max_length=200)


@router.patch('/admin/video', response_model=Payload)
async def update_video(data: VideoInput, p=Depends(principal)):
    await authorize(p, 'settings:update')
    domain = data.daily_domain.strip().rstrip('/')
    if domain and not domain.startswith('http'):
        domain = f'https://{domain}'
    if domain and not domain.endswith('.daily.co'):
        raise HTTPException(422, 'Use your Daily.co domain, for example https://moonlight.daily.co')
    changes = {'daily_domain': domain}
    if data.daily_api_key.strip():
        changes['daily_api_key'] = encrypt_secret(data.daily_api_key.strip())
    await db.settings.update_one({'org_id': p['org_id']}, {'$set': changes, '$inc': {'version': 1}})
    await audit(p, 'settings:update', 'video')
    return await _return_settings(p['org_id'])


@router.post('/admin/video/test', response_model=Payload)
async def test_video(p=Depends(principal)):
    await authorize(p, 'settings:update')
    from video import test_connection
    result = await test_connection(p['org_id'])
    await audit(p, 'settings:update', 'video:test')
    return result


@router.get('/admin/audit', response_model=Payload)
async def audit_log(p=Depends(principal)):
    return {'items': await ScopedRepo(p).list('audit', 'audit:read', limit=100)}


@router.post('/admin/children/{child_id}/revoke-guardian', response_model=Payload)
async def revoke(child_id: str, p=Depends(principal)):
    await authorize(p, 'access:revoke')
    await ScopedRepo(p).one('children', 'children:read', child_id)
    await db.children.update_one({'org_id': p['org_id'], 'id': child_id}, {'$set': {'guardian_ids': []}, '$inc': {'version': 1}})
    await audit(p, 'access:revoke', child_id)
    return {'message': 'Guardian access revoked. Existing sessions will lose child access immediately.'}


MEDIA_MIME = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}


async def _return_settings(org_id):
    return _sanitize_settings(await db.settings.find_one({'org_id': org_id}, {'_id': 0, 'org_id': 0}))


@router.post('/admin/media', response_model=Payload)
async def upload_media(slot: str = Form(...), name: str = Form(''), role: str = Form(''), slug: str = Form(''), file: UploadFile = File(None), p=Depends(principal)):
    await authorize(p, 'settings:update')
    if slot not in {'hero', 'director', 'team_photo', 'team', 'therapy'}:
        raise HTTPException(422, 'Unknown image slot.')
    path = ''
    if file is not None:
        if file.content_type not in MEDIA_MIME:
            raise HTTPException(422, 'Please upload a JPG, PNG, WEBP or GIF image.')
        data = await file.read(6 * 1024 * 1024 + 1)
        await file.close()
        if len(data) > 6 * 1024 * 1024:
            raise HTTPException(422, 'Image must be under 6 MB.')
        try:
            normalized, width, height = await asyncio.to_thread(validate_and_normalize_image, data)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        except RuntimeError as exc:
            raise HTTPException(503, str(exc) or 'The virus scanner is not ready. Please try again in a few minutes.')
        try:
            result = await asyncio.to_thread(put_object, f'{APP_NAME}/{p["org_id"]}/public/{uuid.uuid4()}.webp', normalized, 'image/webp')
        except Exception:
            logging.getLogger('storage').exception('Site image upload failed')
            raise HTTPException(503, 'The image could not be saved to storage. Check the server storage settings and try again.')
        path = result['path']
    if slot == 'team':
        if not name.strip() or not role.strip():
            raise HTTPException(422, 'A name and role are required for a team member.')
        member = {'id': uid(), 'name': name.strip()[:80], 'role': role.strip()[:80], 'photo': path}
        await db.settings.update_one({'org_id': p['org_id']}, {'$push': {'team': member}, '$inc': {'version': 1}})
    elif slot == 'hero':
        if not path:
            raise HTTPException(422, 'Please choose an image to upload.')
        await db.settings.update_one({'org_id': p['org_id']}, {'$push': {'hero_images': path}, '$inc': {'version': 1}})
    elif slot == 'therapy':
        if not path:
            raise HTTPException(422, 'Please choose an image to upload.')
        if slug not in THERAPY_SLUGS:
            raise HTTPException(422, 'Unknown therapy.')
        await db.settings.update_one({'org_id': p['org_id']}, {'$set': {f'therapy_images.{slug}': path}, '$inc': {'version': 1}})
    else:
        if not path:
            raise HTTPException(422, 'Please choose an image to upload.')
        field = 'director_photo' if slot == 'director' else slot
        await db.settings.update_one({'org_id': p['org_id']}, {'$set': {field: path}, '$inc': {'version': 1}})
    await audit(p, 'settings:update', f'media:{slot}')
    cms._notify_change(p['org_id'])
    return await _return_settings(p['org_id'])


class MediaRemoveInput(Input):
    slot: Literal['hero', 'team', 'director', 'team_photo', 'therapy']
    value: str = Field(default='', max_length=400)


@router.post('/admin/media/remove', response_model=Payload)
async def remove_media(data: MediaRemoveInput, p=Depends(principal)):
    await authorize(p, 'settings:update')
    if data.slot == 'hero':
        await db.settings.update_one({'org_id': p['org_id']}, {'$pull': {'hero_images': data.value}, '$inc': {'version': 1}})
    elif data.slot == 'team':
        await db.settings.update_one({'org_id': p['org_id']}, {'$pull': {'team': {'id': data.value}}, '$inc': {'version': 1}})
    elif data.slot == 'therapy':
        await db.settings.update_one({'org_id': p['org_id']}, {'$unset': {f'therapy_images.{data.value}': ''}, '$inc': {'version': 1}})
    else:
        field = 'director_photo' if data.slot == 'director' else data.slot
        await db.settings.update_one({'org_id': p['org_id']}, {'$set': {field: ''}, '$inc': {'version': 1}})
    await audit(p, 'settings:update', f'media-remove:{data.slot}')
    cms._notify_change(p['org_id'])
    return await _return_settings(p['org_id'])