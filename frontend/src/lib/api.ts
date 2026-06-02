/**
 * Typed API client for the Auto-Apply Job Agent backend.
 * All requests are cookie-authenticated (credentials: 'include').
 */

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
    this.name = 'ApiError';
  }
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  isFormData = false,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (!isFormData && body) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    credentials: 'include',
    body: isFormData
      ? (body as FormData)
      : body
      ? JSON.stringify(body)
      : undefined,
  });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204 || res.headers.get('content-length') === '0') {
    return {} as T;
  }

  return res.json();
}

// ─── Auth ─────────────────────────────────────────────────────────────────

export interface UserResponse {
  id: string;
  email: string;
  role: string;
  onboarding_complete: boolean;
}

export const authApi = {
  signup: (email: string, password: string, invite_code: string) =>
    request<UserResponse>('POST', '/auth/signup', { email, password, invite_code }),

  login: (email: string, password: string) =>
    request<UserResponse>('POST', '/auth/login', { email, password }),

  logout: () => request<{ ok: boolean }>('POST', '/auth/logout'),

  me: () => request<UserResponse>('GET', '/auth/me'),

  resetRequest: (email: string) =>
    request<{ ok: boolean; message: string }>('POST', '/auth/reset/request', { email }),

  resetConfirm: (token: string, new_password: string) =>
    request<{ ok: boolean }>('POST', '/auth/reset/confirm', { token, new_password }),
};

// ─── Onboarding / Profile ─────────────────────────────────────────────────

export interface ProfileData {
  id: string;
  full_name: string;
  contact: Record<string, string>;
  summary: string;
  skills: string[];
  experience: ExperienceEntry[];
  education: EducationEntry[];
  certifications: CertEntry[];
  resume_file_id: string | null;
}

export interface ExperienceEntry {
  company: string;
  title: string;
  start_date: string;
  end_date: string;
  location: string;
  remote: boolean;
  bullets: string[];
}

export interface EducationEntry {
  institution: string;
  degree: string;
  field: string;
  start_date: string;
  end_date: string;
  gpa: string;
}

export interface CertEntry {
  name: string;
  issuer: string;
  date: string;
}

export const profileApi = {
  uploadResume: async (file: File): Promise<{ file_id: string; profile: ProfileData }> => {
    const form = new FormData();
    form.append('file', file);
    return request('POST', '/onboarding/resume', form, true);
  },

  getProfile: () => request<ProfileData>('GET', '/profile'),

  updateProfile: (data: Omit<ProfileData, 'id' | 'resume_file_id'>) =>
    request<ProfileData>('PUT', '/profile', data),
};

// ─── Settings ─────────────────────────────────────────────────────────────

export interface UserSettings {
  search: {
    titles: string[];
    exclude_titles: string[];
    locations: string[];
    remote_only: boolean;
  };
  sources: {
    companies: { name: string; source: string; board_token: string }[];
    broad_search: boolean;
  };
  standard_answers: {
    work_authorization: string;
    needs_sponsorship: boolean;
    salary_expectation: number | null;
    notice_period_days: number;
    willing_to_relocate: boolean;
    eeo: Record<string, string>;
  };
  match_prefs: {
    min_score: number;
    max_applications_per_day: number;
    weights: Record<string, number>;
  };
  submission_mode: 'auto' | 'review';
  schedule_cron: string;
  notifications: Record<string, boolean>;
}

export const settingsApi = {
  get: () => request<UserSettings>('GET', '/settings'),
  update: (data: Partial<UserSettings>) => request<UserSettings>('PUT', '/settings', data),
  completeOnboarding: () => request<{ ok: boolean }>('POST', '/settings/complete-onboarding'),
  resolveCompany: (company_name: string) =>
    request<{ found: boolean; source: string | null; board_token: string | null; company: string }>(
      'POST', '/settings/resolve-company', { company_name }
    ),
};

// ─── Jobs ─────────────────────────────────────────────────────────────────

export interface JobListItem {
  id: string;
  company: string;
  title: string;
  location: string;
  remote: boolean;
  source: string;
  status: string;
  apply_url: string;
  posted_at: string | null;
  match_score: number | null;
  match_reasons: string[];
}

export interface JobDetail extends JobListItem {
  description: string;
  requirements: string[];
  compensation: Record<string, unknown>;
  matched_skills: string[];
  missing_skills: string[];
}

export const jobsApi = {
  list: (params?: { status?: string; source?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set('status', params.status);
    if (params?.source) q.set('source', params.source);
    if (params?.limit) q.set('limit', String(params.limit));
    if (params?.offset) q.set('offset', String(params.offset));
    return request<JobListItem[]>('GET', `/jobs?${q}`);
  },

  get: (id: string) => request<JobDetail>('GET', `/jobs/${id}`),
};

// ─── Applications ─────────────────────────────────────────────────────────

export interface ApplicationItem {
  id: string;
  job_id: string;
  status: string;
  submit_method: string;
  attempts: number;
  submitted_at: string | null;
  created_at: string;
  error_message: string;
  job_company: string;
  job_title: string;
  job_location: string;
  job_source: string;
}

export interface ApplicationDetail extends ApplicationItem {
  request_data: Record<string, unknown>;
  response_data: Record<string, unknown>;
  cover_letter: string;
  tailored_profile: Record<string, unknown>;
  screening_answers: Record<string, string>;
}

export const applicationsApi = {
  list: (params?: { status?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set('status', params.status);
    if (params?.limit) q.set('limit', String(params.limit));
    return request<ApplicationItem[]>('GET', `/applications?${q}`);
  },

  get: (id: string) => request<ApplicationDetail>('GET', `/applications/${id}`),
  approve: (id: string) => request<{ status: string; message: string }>('POST', `/applications/${id}/approve`),
  skip: (id: string) => request<{ status: string }>('POST', `/applications/${id}/skip`),
  exportCsv: () => `${BASE_URL}/applications/export/csv`,
};

// ─── Runs ─────────────────────────────────────────────────────────────────

export interface RunItem {
  id: string;
  status: string;
  trigger: string;
  sourced_count: number;
  matched_count: number;
  tailored_count: number;
  submitted_count: number;
  review_count: number;
  failed_count: number;
  error_message: string;
  started_at: string;
  completed_at: string | null;
}

export interface DashboardStats {
  total_matched: number;
  awaiting_review: number;
  applied_this_week: number;
  total_submitted: number;
  total_failed: number;
  total_skipped: number;
  latest_run: { id: string; status: string; started_at: string; completed_at: string | null } | null;
}

export const runsApi = {
  list: () => request<RunItem[]>('GET', '/runs'),
  trigger: () => request<{ ok: boolean; message: string }>('POST', '/runs/trigger'),
  dashboardStats: () => request<DashboardStats>('GET', '/runs/stats/dashboard'),
};

export { ApiError };
