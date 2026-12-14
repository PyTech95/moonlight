import { useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowUpRight, CheckCircle2, Phone, ShieldCheck, ArrowLeft } from 'lucide-react';
import { Button } from '../components/ui/button';
import { api, errorText } from '../lib/api';
import { useOrganization } from '../lib/context';
import { useContent, Lines } from '../lib/cms';
import { useSeo, siteGraph, breadcrumbLd } from '../lib/useSeo';
import { EXTRA_INTERESTS } from '../components/BookingModal';

export default function Assessment() {
  const { organization } = useOrganization();
  const content = useContent();
  const { t, therapies } = content;
  const [params] = useSearchParams();
  const isDemo = organization?.app_mode === 'demo';
  const interests = [...therapies.map((s) => s.title), ...EXTRA_INTERESTS];
  useSeo({
    title: t('seo.book.title'),
    description: t('seo.book.description'),
    path: '/book-assessment',
    jsonLd: siteGraph(content, {
      org: organization,
      extra: [
        breadcrumbLd([
          { name: 'Home', path: '/' },
          { name: 'Book an assessment', path: '/book-assessment' },
        ]),
      ],
    }),
  });
  const [form, setForm] = useState({
    guardian_name: '',
    phone: '+91 ',
    email: '',
    service: interests.includes(params.get('service')) ? params.get('service') : 'I am not sure',
    source: (params.get('source') || 'Website').slice(0, 90),
    contact_time: 'Any time',
    contact_preference: 'Phone',
    consent: false,
    country: 'India',
  });
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(''),
    [result, setResult] = useState(null);
  const key = useRef(crypto.randomUUID());
  const change = (e) => {
    setError('');
    setForm({ ...form, [e.target.name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  };
  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      const { data } = await api.post(
        '/enquiries',
        { ...form, email: form.email || null },
        { headers: { 'Idempotency-Key': key.current } },
      );
      setResult(data);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };
  if (result)
    return (
      <section className="container section-pad success-page">
        <CheckCircle2 size={54} />
        <span className="eyebrow">YOUR FIRST STEP IS TAKEN</span>
        <h1 data-testid="enquiry-success-title">Your request is safely with us.</h1>
        <p data-testid="enquiry-success-message">
          {isDemo
            ? 'Your demonstration enquiry has been saved. This is a request, not a confirmed appointment. No email or phone notification has been sent.'
            : t('book.success')}
        </p>
        <div className="reference" data-testid="enquiry-reference">
          Reference <strong>{result.reference}</strong>
        </div>
        {isDemo && <p>The admissions team can now see this request in your isolated demo workspace.</p>}
        <div className="action-row">
          {isDemo && (
            <Link to="/login?demo=admin" className="button primary" data-testid="enquiry-view-admin">
              View in admin demo <ArrowUpRight size={17} />
            </Link>
          )}
          <Link to="/" className="text-link" data-testid="enquiry-back-home">
            Back to home
          </Link>
        </div>
      </section>
    );
  return (
    <section className="section-pad">
      <div className="container assessment-grid">
        <div className="assessment-intro">
          <Link to="/" className="breadcrumb" data-testid="assessment-back">
            <ArrowLeft size={15} /> Back to home
          </Link>
          <span className="eyebrow">{t('book.eyebrow')}</span>
          <h1 data-testid="assessment-title">
            <Lines text={t('book.title')} />
          </h1>
          <p>{t('book.text')}</p>
          <div className="request-explanation" data-testid="assessment-request-explanation">
            <ShieldCheck size={25} />
            <div>
              <strong>{t('book.explain_title')}</strong>
              <p>{t('book.explain_text')}</p>
            </div>
          </div>
          <h2>Prefer a conversation?</h2>
          <a
            className="text-link"
            data-testid="assessment-phone"
            href={organization ? `tel:${organization.phone.replaceAll(' ', '')}` : '/contact'}
          >
            <Phone size={17} />
            {organization?.phone || 'See contact details'}
          </a>
        </div>
        <form className="enquiry-form" onSubmit={submit} data-testid="assessment-form">
          {isDemo && (
            <div className="demo-notice" data-testid="assessment-demo-notice">
              <span className="status yellow">Demonstration</span> Please use fictional contact details. No real
              appointment or notification will be created.
            </div>
          )}
          <div className="field">
            <label htmlFor="guardian-name">
              Guardian’s name <span>*</span>
            </label>
            <input
              id="guardian-name"
              data-testid="guardian-name-input"
              name="guardian_name"
              value={form.guardian_name}
              onChange={change}
              required
              minLength={2}
              maxLength={100}
              placeholder="Your full name"
              autoComplete="name"
            />
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="guardian-phone">
                Phone with country code <span>*</span>
              </label>
              <input
                id="guardian-phone"
                data-testid="guardian-phone-input"
                name="phone"
                type="tel"
                value={form.phone}
                onChange={change}
                required
                placeholder="+91"
                autoComplete="tel"
              />
            </div>
            <div className="field">
              <label htmlFor="guardian-email">
                Email <span className="optional">(optional)</span>
              </label>
              <input
                id="guardian-email"
                data-testid="guardian-email-input"
                name="email"
                type="email"
                value={form.email}
                onChange={change}
                autoComplete="email"
                placeholder="you@example.com"
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="service-interest">What would you like to explore?</label>
            <select
              id="service-interest"
              data-testid="service-interest-select"
              name="service"
              value={form.service}
              onChange={change}
            >
              {interests.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="contact-time">Preferred contact time</label>
              <select
                id="contact-time"
                data-testid="contact-time-select"
                name="contact_time"
                value={form.contact_time}
                onChange={change}
              >
                {['Any time', 'Morning', 'Afternoon', 'Evening'].map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="contact-preference">Contact me by</label>
              <select
                id="contact-preference"
                data-testid="contact-preference-select"
                name="contact_preference"
                value={form.contact_preference}
                onChange={change}
              >
                <option>Phone</option>
                <option>Email</option>
              </select>
            </div>
          </div>
          <div className="field">
            <label htmlFor="country">Country of residence</label>
            <input
              id="country"
              data-testid="country-input"
              name="country"
              value={form.country}
              onChange={change}
              maxLength={80}
              required
            />
          </div>
          <label className="checkbox-label" htmlFor="contact-consent">
            <input
              id="contact-consent"
              data-testid="contact-consent-checkbox"
              name="consent"
              type="checkbox"
              checked={form.consent}
              onChange={change}
              required
            />
            <span>
              I agree to being contacted about this request. This does not include marketing or public image consent.{' '}
              <Link to="/policies/privacy" data-testid="enquiry-privacy-link">
                Privacy information
              </Link>
            </span>
          </label>
          <p className="small muted">Please do not include medical histories or private reports here.</p>
          {error && (
            <div className="error-message" role="alert" data-testid="enquiry-error">
              {error}
            </div>
          )}
          <Button type="submit" className="button primary full-width" disabled={busy} data-testid="submit-enquiry">
            {busy ? 'Saving your request…' : 'Send assessment request'}
            <ArrowUpRight size={18} />
          </Button>
          <p className="form-footnote">Your child’s story starts with a conversation.</p>
        </form>
      </div>
    </section>
  );
}
