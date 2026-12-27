import {
  CATEGORY_LABELS,
  RepositoryError,
  type MatchRequest,
  type Scheme,
  type SchemeCategory,
  type SchemeMatch,
} from '../types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1').replace(/\/$/, '');
type Envelope<T> = { success: boolean; message?: string; data: T; error?: { code?: string; details?: Array<{ message?: string }> } };
type ApiScheme = Record<string, unknown>;

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { Accept: 'application/json', ...(init?.body ? { 'Content-Type': 'application/json' } : {}), ...init?.headers },
    });
  } catch {
    throw new RepositoryError('Could not reach the SchemeSaathi API. Check that the backend is running.', 'offline');
  }
  let body: Envelope<T>;
  try { body = await response.json() as Envelope<T>; }
  catch { throw new RepositoryError('The API returned an unreadable response.', 'invalid-response'); }
  if (!response.ok || !body.success) {
    const detail = body.error?.details?.map((item) => item.message).filter(Boolean).join(' ');
    throw new RepositoryError(detail || body.message || `The API request failed (${response.status}).`, 'unavailable');
  }
  return body.data;
}

export type AuthSession = { access_token: string; user?: { email?: string } };
export async function signIn(email: string, password: string): Promise<AuthSession> {
  return api<AuthSession>('/auth/signin', { method: 'POST', body: JSON.stringify({ email, password }) });
}
export async function signOut(token: string): Promise<void> {
  await api('/auth/signout', { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
}
export async function requestPasswordReset(email: string): Promise<void> {
  await api('/auth/password/reset', { method: 'POST', body: JSON.stringify({ email }) });
}

function strings(value: unknown): string[] {
  if (Array.isArray(value)) return value.map(String).filter(Boolean);
  return typeof value === 'string' && value.trim() ? value.split(/[;|\n]+/).map((part) => part.trim()).filter(Boolean) : [];
}
function text(row: ApiScheme, ...keys: string[]): string {
  for (const key of keys) if (typeof row[key] === 'string' && (row[key] as string).trim()) return (row[key] as string).trim();
  return '';
}
function mapScheme(row: ApiScheme): Scheme {
  const category = (text(row, 'category') || 'students') as SchemeCategory;
  const sourceUrl = text(row, 'source_url', 'official_url');
  const status = text(row, 'source_verification_status') as Scheme['source']['status'];
  const eligibility = text(row, 'eligibility_summary') || 'Review the current eligibility rules with the official department.';
  return {
    id: text(row, 'scheme_id', 'id'),
    name: text(row, 'scheme_name', 'name') || 'Government scheme',
    category,
    department: text(row, 'department_name', 'department') || 'Government department',
    benefitSummary: text(row, 'benefits', 'scheme_description', 'description') || 'See the official source for current benefit details.',
    intendedAudience: text(row, 'target_beneficiaries') || 'See the official scheme guidance for intended beneficiaries.',
    eligibility,
    requiredDocuments: Array.isArray(row.documents) ? row.documents.map((doc) => typeof doc === 'string' ? doc : text(doc as ApiScheme, 'document_name')).filter(Boolean) : [],
    applicationSteps: Array.isArray(row.application_steps) ? row.application_steps.map((step) => typeof step === 'string' ? step : text(step as ApiScheme, 'instructions', 'step_title')).filter(Boolean) : [],
    whatToCheck: eligibility,
    keywords: strings(row.search_tags),
    source: { status: status === 'verified' || status === 'stale' || status === 'unavailable' ? status : 'unverified', url: sourceUrl || undefined, lastChecked: text(row, 'last_verified_at') || undefined },
  };
}
function profilePayload(profile: MatchRequest['profile']) {
  return { state: profile.state, district: profile.district, age_range: profile.ageRange, occupation: profile.occupation, income_range: profile.householdIncomeRange };
}

export interface SchemeRepository {
  search(request: MatchRequest): Promise<SchemeMatch[]>;
  getScheme(id: string): Promise<Scheme | null>;
  getStates(): Promise<string[]>;
  getDistricts(state: string): Promise<string[]>;
  failNextSearchForPreview?(): void;
}

export class ApiSchemeRepository implements SchemeRepository {
  async search(request: MatchRequest): Promise<SchemeMatch[]> {
    if (request.category) {
      const result = await api<Array<{ scheme: ApiScheme; eligibility?: { explanation?: string; status?: string }; why_it_appeared?: string }>>('/discovery/matches', {
        method: 'POST', body: JSON.stringify({ category: request.category, location: { state: request.profile.state, district: request.profile.district }, profile: profilePayload(request.profile), language: 'en' }),
      });
      const matches = result.map((item) => {
        const scheme = mapScheme(item.scheme);
        return { scheme, reason: item.why_it_appeared || `Shown in ${CATEGORY_LABELS[request.category!]} based on your selected location.`, whatToCheck: item.eligibility?.explanation || scheme.whatToCheck };
      });
      const terms = request.query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
      return terms.length ? matches.filter(({ scheme }) => terms.every((term) => [scheme.name, scheme.department, scheme.benefitSummary, scheme.intendedAudience, ...scheme.keywords].join(' ').toLocaleLowerCase().includes(term))) : matches;
    }
    const rows = await api<ApiScheme[]>(`/schemes?${new URLSearchParams({ ...(request.query.trim() ? { keyword: request.query.trim() } : {}), ...(request.profile.state ? { state: request.profile.state } : {}), ...(request.profile.district ? { district: request.profile.district } : {}), limit: '100' })}`);
    return rows.map((row) => { const scheme = mapScheme(row); return { scheme, reason: request.query.trim() ? `Matched your search for “${request.query.trim()}”.` : 'Published and source-verified scheme record.', whatToCheck: scheme.whatToCheck }; });
  }
  async getScheme(id: string): Promise<Scheme | null> {
    try { return mapScheme(await api<ApiScheme>(`/schemes/${encodeURIComponent(id)}`)); }
    catch (error) { if (error instanceof RepositoryError && error.message.includes('not found')) return null; throw error; }
  }
  getStates(): Promise<string[]> { return api('/locations/states'); }
  getDistricts(state: string): Promise<string[]> { return api(`/locations/districts?${new URLSearchParams({ state })}`); }
}

export const schemeRepository: SchemeRepository = new ApiSchemeRepository();
