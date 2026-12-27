export type SchemeCategory = 'students' | 'farmers' | 'jobs' | 'housing';
export type SourceStatus = 'unavailable' | 'unverified' | 'stale' | 'verified';
export type ResultsState =
  | { status: 'idle' }
  | { status: 'loading'; requestId: number }
  | { status: 'matches'; requestId: number; matches: SchemeMatch[] }
  | { status: 'empty'; requestId: number }
  | { status: 'error'; requestId: number; message: string };

export type UserProfileAnswers = {
  state: string | null;
  district: string | null;
  ageRange: string | null;
  occupation: string | null;
  householdIncomeRange: string | null;
};

export type SchemeSource = {
  status: SourceStatus;
  url?: string;
  lastChecked?: string;
};

export type Scheme = {
  id: string;
  name: string;
  category: SchemeCategory;
  department: string;
  benefitSummary: string;
  intendedAudience: string;
  eligibility: string;
  requiredDocuments: string[];
  applicationSteps: string[];
  whatToCheck: string;
  keywords: string[];
  source: SchemeSource;
};

export type MatchRequest = {
  query: string;
  category: SchemeCategory | null;
  profile: UserProfileAnswers;
};

export type SchemeMatch = {
  scheme: Scheme;
  reason: string;
  whatToCheck: string;
};

export type RepositoryErrorCode = 'offline' | 'unavailable' | 'invalid-response';

export class RepositoryError extends Error {
  constructor(
    message: string,
    readonly code: RepositoryErrorCode,
  ) {
    super(message);
    this.name = 'RepositoryError';
  }
}

export const EMPTY_PROFILE: UserProfileAnswers = {
  state: null,
  district: null,
  ageRange: null,
  occupation: null,
  householdIncomeRange: null,
};

export const CATEGORY_LABELS: Record<SchemeCategory, string> = {
  students: 'Students',
  farmers: 'Farmers',
  jobs: 'Jobs',
  housing: 'Housing',
};
