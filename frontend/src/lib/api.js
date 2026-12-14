import axios from 'axios';

export const api = axios.create({ baseURL: `${process.env.REACT_APP_BACKEND_URL}/api`, withCredentials: true });
const BACKEND = process.env.REACT_APP_BACKEND_URL;
export const mediaUrl = (v) => (!v ? '' : String(v).startsWith('http') ? v : `${BACKEND}/api/public/media/${v}`);
let csrf = '';
export const setCsrf = (value) => {
  csrf = value || '';
};
api.interceptors.request.use((config) => {
  if (csrf && !['get', 'head', 'options'].includes(config.method)) config.headers['X-CSRF-Token'] = csrf;
  return config;
});
// Built-in validation messages name no field ("String should have at least 8 characters"), so add the field.
const GENERIC = [
  [/^String should have at least (\d+) characters?$/, 'should have at least $1 characters'],
  [/^String should have at most (\d+) characters?$/, 'should have at most $1 characters'],
  [/^Field required$/, 'is required'],
  [/^value is not a valid email address.*$/i, 'is not a valid email address'],
  [/^Input should be a valid (number|integer).*$/, 'should be a number'],
];
const validationText = (item) => {
  const msg = String(item.msg || '').replace('Value error, ', '');
  const rule = GENERIC.find(([re]) => re.test(msg));
  if (!rule) return msg;
  const key = String((item.loc || []).filter((part) => part !== 'body').slice(-1)[0] || '');
  const field = key ? key.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase()) : 'This field';
  return `${field} ${msg.replace(rule[0], rule[1])}.`;
};
export const errorText = (error) => {
  const detail = error.response?.data?.detail;
  if (Array.isArray(detail)) return detail.map(validationText).join(' ');
  if (detail && typeof detail === 'object' && detail.message) return detail.message;
  return typeof detail === 'string' ? detail : 'We couldn’t connect. Please try again.';
};
export const dateLabel = (value) =>
  new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: 'numeric',
    month: 'short',
    weekday: 'short',
  }).format(new Date(value));
export const timeLabel = (value) =>
  new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', hour: 'numeric', minute: '2-digit' }).format(
    new Date(value),
  );
export const errorDetail = (error) => {
  const detail = error.response?.data?.detail;
  return detail && typeof detail === 'object' && !Array.isArray(detail) ? detail : null;
};
