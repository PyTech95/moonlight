import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarDays, Users, ClipboardCheck, ArrowUpRight, BookOpen, ShieldCheck } from 'lucide-react';
import { useWorkspace, PortalHeading, EmptyState } from '../components/PortalLayout';
import { SessionList, attendanceOpen } from '../components/SessionList';
import { MorePage } from './Parent';
import { dateLabel } from '../lib/api';
import { StaffPracticePage } from '../components/practice/StaffPractice';
import { TeamSpace } from '../components/team/TeamSpace';
import { ClassesPage } from '../components/classes/ClassesPage';
import { ScheduleBoard } from '../components/ops/ScheduleBoard';
import { AdminChildren } from './AdminChildren';
import { Billing } from './Billing';

export default function Staff() {
  const { view = 'today' } = useParams(),
    { data, user } = useWorkspace(),
    [selected, setSelected] = useState(null),
    [filter, setFilter] = useState('Today');
  const desk = ['reception', 'finance'].includes(user?.access_profile);
  if (view === 'more') return <MorePage />;
  if (view === 'billing' || (view === 'today' && user?.access_profile === 'finance')) return <Billing />;
  if (view === 'children' && desk) return <AdminChildren />;
  if (view === 'schedule')
    return (
      <>
        <PortalHeading
          eyebrow={desk ? 'THE CENTER’S SHARED AGENDA' : 'YOUR WEEK'}
          title={desk ? 'Schedule' : 'My week'}
          subtitle={desk ? 'Book sessions with clash checks and answer family requests.' : 'Your sessions this week. Tap one to mark attendance or join an online session.'}
        />
        <ScheduleBoard mode={user?.access_profile === 'reception' ? 'manage' : 'therapist'} />
      </>
    );
  if (view === 'practice') return <StaffPracticePage />;
  if (view === 'team')
    return (
      <>
        <PortalHeading
          eyebrow="CHILD SUPPORT TEAM"
          title="Support plans"
          subtitle="Publish goals and school activities, review proposals and answer teacher guidance requests."
        />
        <TeamSpace children={data.children} />
      </>
    );
  if (view === 'classes') return <ClassesPage role="staff" />;
  if (view === 'children')
    return (
      <>
        <PortalHeading
          eyebrow="YOUR ASSIGNED CASELOAD"
          title="Every child. An individual story."
          subtitle="Only children assigned to you are shown."
        />
        <div className="children-grid">
          {data.children.map((c) => (
            <button
              className={`child-record ${selected === c.id ? 'selected' : ''}`}
              key={c.id}
              data-testid={`staff-child-${c.id}`}
              onClick={() => setSelected(selected === c.id ? null : c.id)}
              aria-expanded={selected === c.id}
            >
              <span className="child-avatar">{c.initials}</span>
              <div>
                <h2>{c.name}</h2>
                <p>{c.age_label}</p>
                <span className="status sage">Assigned to you</span>
              </div>
              <ArrowUpRight size={18} />
            </button>
          ))}
        </div>
        {selected &&
          (() => {
            const c = data.children.find((c) => c.id === selected);
            return (
              <section className="selected-child" data-testid="staff-selected-child">
                <h2>{c.name} · Shared context</h2>
                <p>{c.communication}</p>
                <h3>Participation goals</h3>
                <ul className="check-list">
                  {c.goals.map((g) => (
                    <li key={g}>
                      <ClipboardCheck size={17} />
                      {g}
                    </li>
                  ))}
                </ul>
                <div className="review-panel">
                  <ShieldCheck size={20} />
                  <p>
                    These are family-facing observations. Signed clinical notes are kept outside the portal for
                    now.
                  </p>
                </div>
              </section>
            );
          })()}
      </>
    );
  const today = data.appointments.filter((a) => dateLabel(a.starts_at) === dateLabel(new Date()));
  return (
    <>
      <PortalHeading
        title="A thoughtful start to your day."
        subtitle="Your agenda, your children, and a little room to plan."
        action={<span className="status sage">Care team</span>}
      />
      <div className="stat-grid three">
        <div className="stat-card" data-testid="staff-stat-sessions">
          <CalendarDays />
          <span>Today’s sessions</span>
          <strong>{today.length}</strong>
          <small>Scheduled today</small>
        </div>
        <div className="stat-card" data-testid="staff-stat-children">
          <Users />
          <span>Assigned children</span>
          <strong>{data.children.length}</strong>
          <small>Your permitted caseload</small>
        </div>
        <div className="stat-card" data-testid="staff-stat-attendance">
          <ClipboardCheck />
          <span>Attendance to record</span>
          <strong>{today.filter((a) => a.attendance === 'Not recorded' && attendanceOpen(a)).length}</strong>
          <small>Session records, not premises visits</small>
        </div>
      </div>
      <section className="portal-section">
        <div className="portal-section-heading">
          <h2>
            <CalendarDays size={20} /> Your daily agenda
          </h2>
          <div className="filter-bar inline">
            {['Today', 'All sessions'].map((f) => (
              <button
                className={filter === f ? 'filter active' : 'filter'}
                aria-pressed={filter === f}
                data-testid={`staff-filter-${f.replaceAll(' ', '-').toLowerCase()}`}
                key={f}
                onClick={() => setFilter(f)}
              >
                {f}
              </button>
            ))}
          </div>
        </div>
        <SessionList sessions={filter === 'Today' ? today : data.appointments} />
      </section>
      <div className="staff-bottom">
        <div>
          <span className="eyebrow">AFTER THE SESSION</span>
          <h2>Share the next few steps.</h2>
          <p>Record a short home-practice guide so the family can repeat the activity with confidence.</p>
          <Link to="/portal/staff/practice" className="text-link" data-testid="staff-create-practice-guide">
            Create a home guide <ArrowUpRight size={17} />
          </Link>
        </div>
        <div className="documentation-note">
          <ShieldCheck size={25} />
          <div>
            <strong>Keep recordings focused and private.</strong>
            <p>
              Share only the activity instructions, confirm guardian consent, and never record a full therapy session.
            </p>
          </div>
        </div>
      </div>
    </>
  );
}
