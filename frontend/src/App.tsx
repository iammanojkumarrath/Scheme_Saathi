import { useEffect, useRef, useState, type ReactNode } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BadgeCheck,
  BriefcaseBusiness,
  Check,
  ChevronRight,
  CircleAlert,
  CircleHelp,
  ExternalLink,
  FileText,
  GraduationCap,
  House,
  Info,
  ListChecks,
  RotateCw,
  Search,
  ShieldCheck,
  Sprout,
  UserRound,
  Wallet,
  X,
} from 'lucide-react';
import { requestPasswordReset, schemeRepository, signIn, signOut } from './data/repository';
import {
  CATEGORY_LABELS,
  EMPTY_PROFILE,
  type MatchRequest,
  type ResultsState,
  type Scheme,
  type SchemeCategory,
  type SchemeMatch,
  type SourceStatus,
  type UserProfileAnswers,
} from './types';

type Screen = 'home' | 'question' | 'review' | 'matches' | 'details' | 'source' | 'help' | 'sign-in' | 'reset';

const CATEGORIES: { id: SchemeCategory; icon: typeof GraduationCap; detail: string }[] = [
  { id: 'students', icon: GraduationCap, detail: 'Education and learning' },
  { id: 'farmers', icon: Sprout, detail: 'Farming and rural life' },
  { id: 'jobs', icon: BriefcaseBusiness, detail: 'Work and skills' },
  { id: 'housing', icon: House, detail: 'A place to call home' },
];

const AGE_RANGES = ['Under 18', '18–24', '25–34', '35–44', '45–59', '60 or older'];
const OCCUPATIONS = ['Student', 'Farmer', 'Salaried worker', 'Self-employed', 'Looking for work', 'Homemaker', 'Other'];
const INCOME_RANGES = ['Under ₹1 lakh', '₹1–3 lakh', '₹3–5 lakh', 'Above ₹5 lakh', 'Prefer not to say'];

function screenFromPath(path: string): Screen {
  if (path === '/help') return 'help';
  if (path === '/sign-in') return 'sign-in';
  if (path === '/reset') return 'reset';
  if (path.startsWith('/matches')) return 'matches';
  if (path.startsWith('/questions/review')) return 'review';
  if (path.startsWith('/questions/')) return 'question';
  if (path.endsWith('/source')) return 'source';
  if (path.startsWith('/schemes/')) return 'details';
  return 'home';
}

function questionStepFromPath(path: string): number {
  if (path.endsWith('/about')) return 2;
  if (path.endsWith('/income')) return 3;
  return 1;
}

function pathFor(screen: Screen, schemeId?: string, step = 1): string {
  if (screen === 'question') return '/questions/' + (step === 1 ? 'location' : step === 2 ? 'about' : 'income');
  if (screen === 'review') return '/questions/review';
  if (screen === 'matches') return '/matches';
  if (screen === 'details') return '/schemes/' + (schemeId ?? 'demo');
  if (screen === 'source') return '/schemes/' + (schemeId ?? 'demo') + '/source';
  if (screen === 'help') return '/help';
  if (screen === 'sign-in') return '/sign-in';
  if (screen === 'reset') return '/reset';
  return '/';
}

function allowedGovernmentUrl(value?: string): URL | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    const host = url.hostname.toLowerCase();
    if (url.protocol !== 'https:' || !(host.endsWith('.gov.in') || host === 'gov.in' || host.endsWith('.nic.in'))) return null;
    return url;
  } catch {
    return null;
  }
}

function App() {
  const [screen, setScreen] = useState<Screen>(() => screenFromPath(window.location.pathname));
  const [questionStep, setQuestionStep] = useState(() => questionStepFromPath(window.location.pathname));
  const [editingReview, setEditingReview] = useState(false);
  const [answers, setAnswers] = useState<UserProfileAnswers>(EMPTY_PROFILE);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<SchemeCategory | null>(null);
  const [results, setResults] = useState<ResultsState>({ status: 'idle' });
  const [activeScheme, setActiveScheme] = useState<Scheme | null>(null);
  const [activeMatch, setActiveMatch] = useState<SchemeMatch | null>(null);
  const [sourceBack, setSourceBack] = useState<'matches' | 'details' | 'help'>('matches');
  const [sourcePreviewOnly, setSourcePreviewOnly] = useState(false);
  const [announcement, setAnnouncement] = useState('');
  const [states, setStates] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [authToken, setAuthToken] = useState(() => sessionStorage.getItem('schemesaathi_access_token') ?? '');
  const resultRequestId = useRef(0);
  const lastRequest = useRef<MatchRequest>({ query: '', category: null, profile: EMPTY_PROFILE });
  const resultsScrollY = useRef(0);
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    void schemeRepository.getStates().then(setStates).catch(() => setAnnouncement('Location options are unavailable until the backend is connected.'));
  }, []);

  useEffect(() => {
    if (!answers.state) { setDistricts([]); return; }
    let active = true;
    void schemeRepository.getDistricts(answers.state).then((items) => { if (active) setDistricts(items); })
      .catch(() => { if (active) setDistricts([]); });
    return () => { active = false; };
  }, [answers.state]);

  useEffect(() => {
    const handlePopState = (event: PopStateEvent) => {
      const saved = event.state as { screen?: Screen; schemeId?: string; step?: number } | null;
      const next = saved?.screen ?? screenFromPath(window.location.pathname);
      setScreen(next);
      if (saved?.step) setQuestionStep(saved.step);
      else if (next === 'question') setQuestionStep(questionStepFromPath(window.location.pathname));
      if (saved?.schemeId) void schemeRepository.getScheme(saved.schemeId).then((scheme) => setActiveScheme(scheme));
      if (next === 'matches') window.requestAnimationFrame(() => window.scrollTo(0, resultsScrollY.current));
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  function navigate(next: Screen, options: { schemeId?: string; step?: number; keepScroll?: boolean } = {}) {
    window.history.pushState(
      { screen: next, schemeId: options.schemeId, step: options.step },
      '',
      pathFor(next, options.schemeId, options.step ?? questionStep),
    );
    setScreen(next);
    if (!options.keepScroll) {
      window.scrollTo({ top: 0, behavior: 'auto' });
      window.requestAnimationFrame(() => mainRef.current?.focus({ preventScroll: true }));
    }
  }

  async function submitSearch(request: MatchRequest = { query, category, profile: answers }, forceError = false) {
    const id = ++resultRequestId.current;
    const snapshot: MatchRequest = { ...request, profile: { ...request.profile } };
    lastRequest.current = snapshot;
    if (forceError) schemeRepository.failNextSearchForPreview?.();
    setResults({ status: 'loading', requestId: id });
    setAnnouncement('Loading verified scheme records.');
    if (screen !== 'matches') navigate('matches');

    try {
      const matches = await schemeRepository.search(snapshot);
      if (id !== resultRequestId.current) return;
      if (matches.length) {
        setResults({ status: 'matches', requestId: id, matches });
        setAnnouncement(matches.length + (matches.length === 1 ? ' scheme found.' : ' schemes found.'));
      } else {
        setResults({ status: 'empty', requestId: id });
        setAnnouncement('No schemes found. You can change your search or filters.');
      }
    } catch {
      if (id !== resultRequestId.current) return;
      setResults({
        status: 'error',
        requestId: id,
        message: 'The backend could not load scheme records. Your answers are still here.',
      });
      setAnnouncement('Connection issue. Your answers are still here.');
    }
  }

  function startQuestions() {
    setEditingReview(false);
    setQuestionStep(1);
    navigate('question', { step: 1 });
  }

  function startCategorySearch(nextCategory: SchemeCategory) {
    setCategory(nextCategory);
    setQuery('');
    void submitSearch({ query: '', category: nextCategory, profile: answers });
  }

  function changeQuestion(nextStep: number) {
    setQuestionStep(nextStep);
    navigate('question', { step: nextStep });
  }

  function continueQuestion() {
    if (editingReview) {
      setEditingReview(false);
      navigate('review');
      return;
    }
    if (questionStep === 3) navigate('review');
    else changeQuestion(questionStep + 1);
  }

  function skipQuestion() {
    setAnswers((current) => {
      if (questionStep === 1) return { ...current, state: null, district: null };
      if (questionStep === 2) return { ...current, ageRange: null, occupation: null };
      return { ...current, householdIncomeRange: null };
    });
    if (editingReview) {
      setEditingReview(false);
      navigate('review');
    } else if (questionStep === 3) navigate('review');
    else changeQuestion(questionStep + 1);
  }

  function backQuestion() {
    if (editingReview) {
      setEditingReview(false);
      navigate('review');
      return;
    }
    if (questionStep === 1) navigate('home');
    else changeQuestion(questionStep - 1);
  }

  function editAnswer(step: number) {
    setEditingReview(true);
    changeQuestion(step);
  }

  function clearAnswers() {
    setAnswers({ ...EMPTY_PROFILE });
    setEditingReview(false);
    navigate('home');
  }

  async function openDetails(match: SchemeMatch) {
    resultsScrollY.current = window.scrollY;
    setActiveMatch(match);
    setActiveScheme(match.scheme);
    navigate('details', { schemeId: match.scheme.id });
    try {
      const fullScheme = await schemeRepository.getScheme(match.scheme.id);
      if (fullScheme) setActiveScheme(fullScheme);
    } catch {
      setAnnouncement('Full scheme details could not be loaded. Showing the search result details.');
    }
  }

  function openSource(scheme: Scheme, from: 'matches' | 'details' | 'help', previewStatus?: SourceStatus) {
    if (scheme.source.status === 'verified' && !previewStatus) {
      const verifiedUrl = allowedGovernmentUrl(scheme.source.url);
      if (verifiedUrl) {
        window.open(verifiedUrl.toString(), '_blank', 'noopener,noreferrer');
        return;
      }
    }
    if (from === 'matches') resultsScrollY.current = window.scrollY;
    if (from === 'matches' && results.status === 'matches') {
      setActiveMatch(results.matches.find((match) => match.scheme.id === scheme.id) ?? null);
    }
    setSourceBack(from);
    setSourcePreviewOnly(Boolean(previewStatus));
    const verifiedUrl = scheme.source.status === 'verified' ? allowedGovernmentUrl(scheme.source.url) : null;
    const sourceToShow = previewStatus
      ? { ...scheme, source: { ...scheme.source, status: previewStatus } }
      : scheme.source.status === 'verified' && !verifiedUrl
        ? { ...scheme, source: { ...scheme.source, status: 'unverified' as const } }
        : scheme;
    setActiveScheme(sourceToShow);
    navigate('source', { schemeId: scheme.id });
  }

  async function previewSource(status: SourceStatus) {
    const first = await schemeRepository.getScheme('demo-student-support');
    if (first) openSource(first, 'help', status);
  }

  function returnFromSource() {
    navigate(sourceBack, { schemeId: activeScheme?.id, keepScroll: sourceBack === 'matches' });
    if (sourceBack === 'matches') window.requestAnimationFrame(() => window.scrollTo(0, resultsScrollY.current));
  }

  function restart() {
    setAnswers({ ...EMPTY_PROFILE });
    setQuery('');
    setCategory(null);
    setResults({ status: 'idle' });
    setEditingReview(false);
    navigate('home');
  }

  async function handleSignOut() {
    try { await signOut(authToken); } catch { /* Clear the local session even if the API is unavailable. */ }
    sessionStorage.removeItem('schemesaathi_access_token');
    sessionStorage.removeItem('schemesaathi_email');
    setAuthToken('');
    setAnnouncement('You have signed out.');
  }

  return (
    <div className="app-shell">
      <Header
        onHome={() => navigate('home')}
        onHelp={() => navigate('help')}
        onSignIn={() => authToken ? void handleSignOut() : navigate('sign-in')}
        signedIn={Boolean(authToken)}
      />
      <main id="main-content" className="main-content" tabIndex={-1} ref={mainRef}>
        <div className="sr-only" aria-live="polite" aria-atomic="true">{announcement}</div>
        {screen === 'home' && (
          <HomeView
            query={query}
            onQueryChange={setQuery}
            onSearch={() => {
              setCategory(null);
              void submitSearch({ query, category: null, profile: answers });
            }}
            onStart={startQuestions}
            onCategory={startCategorySearch}
            onHelp={() => navigate('help')}
          />
        )}
        {screen === 'question' && (
          <QuestionView
            step={questionStep}
            answers={answers}
            editing={editingReview}
            states={states}
            districts={districts}
            onChange={setAnswers}
            onBack={backQuestion}
            onContinue={continueQuestion}
            onSkip={skipQuestion}
          />
        )}
        {screen === 'review' && (
          <ReviewView
            answers={answers}
            onEdit={editAnswer}
            onClear={clearAnswers}
            onBack={() => changeQuestion(3)}
            onSearch={() => void submitSearch({ query, category, profile: answers })}
          />
        )}
        {screen === 'matches' && (
          <MatchesView
            results={results}
            query={query}
            category={category}
            onQueryChange={setQuery}
            onCategoryChange={setCategory}
            onSearch={() => void submitSearch({ query, category, profile: answers })}
            onRetry={() => void submitSearch(lastRequest.current)}
            onReview={() => navigate('review')}
            onClearFilters={() => {
              setQuery('');
              setCategory(null);
              void submitSearch({ query: '', category: null, profile: answers });
            }}
            onDetails={openDetails}
            onSource={(scheme) => openSource(scheme, 'matches')}
            onRestart={restart}
          />
        )}
        {screen === 'details' && activeScheme && (
          <DetailsView
            scheme={activeScheme}
            reason={activeMatch?.reason}
            onBack={() => {
              navigate('matches', { keepScroll: true });
              window.requestAnimationFrame(() => window.scrollTo(0, resultsScrollY.current));
            }}
            onSource={() => openSource(activeScheme, 'details')}
            onReview={() => navigate('review')}
          />
        )}
        {screen === 'details' && !activeScheme && <MissingView onBack={() => navigate('matches')} />}
        {screen === 'source' && activeScheme && (
          <SourceView
            scheme={activeScheme}
            previewOnly={sourcePreviewOnly}
            onBack={returnFromSource}
            onDetails={() => {
              setSourcePreviewOnly(false);
              setActiveScheme(activeMatch?.scheme ?? activeScheme);
              navigate('details', { schemeId: activeScheme.id });
            }}
            onOtherMatches={() => {
              setSourcePreviewOnly(false);
              returnFromSource();
            }}
          />
        )}
        {screen === 'source' && !activeScheme && <MissingView onBack={() => navigate('home')} />}
        {screen === 'help' && (
          <HelpView
            onBack={() => navigate('home')}
            onPreviewError={() => void submitSearch(lastRequest.current, true)}
            onPreviewEmpty={() => {
              const emptyRequest = { query: 'no-example-matches-this', category: null, profile: answers };
              setQuery(emptyRequest.query);
              setCategory(null);
              void submitSearch(emptyRequest);
            }}
            onPreviewStale={() => void previewSource('stale')}
          />
        )}
        {screen === 'sign-in' && <AccountPreview onBack={() => navigate('home')} onReset={() => navigate('reset')} onSuccess={(token, email) => {
          sessionStorage.setItem('schemesaathi_access_token', token);
          sessionStorage.setItem('schemesaathi_email', email);
          setAuthToken(token); setAnnouncement(`Signed in as ${email}.`); navigate('home');
        }} />}
        {screen === 'reset' && <ResetPreview onBack={() => navigate('sign-in')} onGuest={() => navigate('home')} />}
      </main>
      <Footer onHelp={() => navigate('help')} />
    </div>
  );
}

function Header({ onHome, onHelp, onSignIn, signedIn }: { onHome: () => void; onHelp: () => void; onSignIn: () => void; signedIn: boolean }) {
  return (
    <header className="site-header">
      <div className="header-inner">
        <button className="brand-button" onClick={onHome} aria-label="SchemeSaathi home">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>SchemeSaathi</span>
        </button>
        <nav className="header-actions" aria-label="Main navigation">
          <span className="language-label"><span className="language-dot" />English</span>
          <button className="header-link" onClick={onHelp}><CircleHelp size={18} />Help</button>
          <button className="header-signin" onClick={onSignIn}>{signedIn ? 'Sign out' : 'Sign in'} {!signedIn && <span className="optional-label">optional</span>}</button>
        </nav>
      </div>
    </header>
  );
}

function HomeView({
  query,
  onQueryChange,
  onSearch,
  onStart,
  onCategory,
  onHelp,
}: {
  query: string;
  onQueryChange: (value: string) => void;
  onSearch: () => void;
  onStart: () => void;
  onCategory: (category: SchemeCategory) => void;
  onHelp: () => void;
}) {
  return (
    <div className="page home-page">
      <section className="hero-grid">
        <div className="hero-copy">
          <p className="eyebrow"><span className="eyebrow-line" />A clearer way to find support</p>
          <h1>Find government schemes that may fit your situation.</h1>
          <p className="hero-description">Answer a few optional questions to explore possible support and see what to check next.</p>
          <div className="hero-actions">
            <button className="button button-primary button-large" onClick={onStart}>Check schemes <ArrowRight size={18} /></button>
            <span className="time-note"><Check size={15} /> A few steps · No account needed</span>
          </div>
          <div className="privacy-points">
            <span><ShieldCheck size={17} /> No login or Aadhaar needed</span>
            <span><Info size={17} /> Records are checked against official sources</span>
          </div>
        </div>
        <div className="hero-art" aria-label="Illustration of a possible match card" role="img">
          <div className="art-sun" />
          <div className="art-leaf art-leaf-one" />
          <div className="art-leaf art-leaf-two" />
          <div className="hero-note"><span className="hero-note-icon"><BadgeCheck size={20} /></span><div><strong>A possible match</strong><span>Explore and check the details</span></div><ChevronRight size={18} /></div>
          <div className="art-label"><span className="art-label-dot" />One small step at a time</div>
        </div>
      </section>

      <section className="home-search-section" aria-labelledby="search-heading">
        <div className="section-heading-row">
          <div><p className="eyebrow eyebrow-small">Already know what you need?</p><h2 id="search-heading">Search or choose a topic</h2></div>
        </div>
        <label className="home-search-label" htmlFor="home-search">Search schemes or a benefit</label>
        <form className="search-form home-search" onSubmit={(event) => { event.preventDefault(); onSearch(); }}>
          <Search size={20} aria-hidden="true" />
          <input id="home-search" value={query} onChange={(event) => onQueryChange(event.target.value)} placeholder="Try “study”, “farm”, or “housing”" />
          {query && <button type="button" className="icon-button search-clear" onClick={() => onQueryChange('')} aria-label="Clear search"><X size={18} /></button>}
          <button className="button button-primary search-submit" type="submit">Search <ArrowRight size={17} /></button>
        </form>
        <div className="category-grid">
          {CATEGORIES.map(({ id, icon: Icon, detail }) => (
            <button className="category-card" key={id} onClick={() => onCategory(id)}>
              <span className={'category-icon category-' + id}><Icon size={22} strokeWidth={1.9} /></span>
              <span className="category-copy"><strong>{CATEGORY_LABELS[id]}</strong><small>{detail}</small></span>
              <ArrowRight className="category-arrow" size={18} />
            </button>
          ))}
        </div>
      </section>

      <section className="home-notice">
        <span className="notice-icon"><ShieldCheck size={21} /></span>
        <div><strong>Your answers are used to search schemes.</strong><p>Answers are sent to this backend to filter published records. No Aadhaar is requested and no application is submitted.</p></div>
        <button className="text-link notice-link" onClick={onHelp}>How this works <ArrowRight size={16} /></button>
      </section>
    </div>
  );
}

function Progress({ step }: { step: number }) {
  const steps = ['Location', 'About you', 'Income', 'Review'];
  return (
    <ol className="progress-list" aria-label={'Step ' + step + ' of 4'}>
      {steps.map((label, index) => {
        const number = index + 1;
        const isComplete = number < step;
        const isCurrent = number === step;
        return <li className={(isComplete ? 'is-complete ' : '') + (isCurrent ? 'is-current' : '')} key={label} aria-current={isCurrent ? 'step' : undefined}>
          <span className="progress-number">{isComplete ? <Check size={15} /> : number}</span><span className="progress-label">{label}</span>
        </li>;
      })}
    </ol>
  );
}

function QuestionView({
  step,
  answers,
  editing,
  states,
  districts,
  onChange,
  onBack,
  onContinue,
  onSkip,
}: {
  step: number;
  answers: UserProfileAnswers;
  editing: boolean;
  states: string[];
  districts: string[];
  onChange: (next: UserProfileAnswers) => void;
  onBack: () => void;
  onContinue: () => void;
  onSkip: () => void;
}) {
  const title = step === 1 ? 'Where do you live?' : step === 2 ? 'A little about you' : 'Household income';
  const subtitle = step === 1
    ? 'Your location can help narrow the examples shown. You can leave it blank.'
    : step === 2
      ? 'Age range and occupation may help narrow possible examples. Both are optional.'
      : 'Some real schemes use income ranges. This optional answer may help narrow examples; you can skip it.';

  return (
    <div className="page flow-page">
      <button className="back-link" onClick={onBack}><ArrowLeft size={17} /> {editing ? 'Back to review' : step === 1 ? 'Back to home' : 'Back'}</button>
      <div className="flow-layout">
        <div className="flow-main">
          <Progress step={step} />
          <div className="flow-title-block"><p className="eyebrow eyebrow-small">Step {step} of 4 · {step === 1 ? 'Optional' : 'Optional'}</p><h1>{title}</h1><p>{subtitle}</p></div>
          {step === 1 && <div className="field-stack">
            <SelectField
              id="state"
              label="State or union territory"
              value={answers.state ?? ''}
              onChange={(value) => onChange({ ...answers, state: value || null, district: null })}
              options={states}
              placeholder="Choose a state"
            />
            <SelectField
              id="district"
              label="District (optional)"
              value={answers.district ?? ''}
              onChange={(value) => onChange({ ...answers, district: value || null })}
              options={districts}
              placeholder={answers.state ? 'Choose a district' : 'Choose a state first'}
              disabled={!answers.state}
              helpId="district-help"
              help="Choose from the backend’s available state and district list."
            />
          </div>}
          {step === 2 && <div className="field-stack">
            <SelectField id="age-range" label="Age range" optional value={answers.ageRange ?? ''} onChange={(value) => onChange({ ...answers, ageRange: value || null })} options={AGE_RANGES} placeholder="Choose an age range" help="A range is enough; no exact age is needed." />
            <SelectField id="occupation" label="Occupation" optional value={answers.occupation ?? ''} onChange={(value) => onChange({ ...answers, occupation: value || null })} options={OCCUPATIONS} placeholder="Choose an occupation" />
          </div>}
          {step === 3 && <div className="field-stack">
            <SelectField id="income-range" label="Yearly household income range" optional value={answers.householdIncomeRange ?? ''} onChange={(value) => onChange({ ...answers, householdIncomeRange: value || null })} options={INCOME_RANGES} placeholder="Choose a range" helpId="income-help" help="A range may help surface examples with income criteria. We never ask for an exact amount." />
            <div className="info-callout"><span><Info size={18} /></span><p><strong>Your choice</strong><br />You can skip this question. Any income limits still need to be checked with the official department.</p></div>
          </div>}
          <div className="flow-actions">
            <button className="button button-primary button-large" onClick={onContinue}>Continue <ArrowRight size={18} /></button>
            <button className="button button-quiet button-large" onClick={onSkip}>Skip for now</button>
          </div>
        </div>
        <aside className="flow-aside">
          <div className="aside-mark"><ShieldCheck size={25} /></div>
          <h2>No personal ID needed</h2>
          <p>Share only what feels useful. These answers are sent to the SchemeSaathi backend to find matching published records.</p>
          <div className="aside-divider" />
          <div className="aside-mini"><span className="mini-icon"><Check size={16} /></span><span>You can skip any question</span></div>
          <div className="aside-mini"><span className="mini-icon"><Check size={16} /></span><span>Change answers before results</span></div>
        </aside>
      </div>
    </div>
  );
}

function SelectField({
  id,
  label,
  value,
  onChange,
  options,
  placeholder,
  optional = false,
  disabled = false,
  help,
  helpId,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: string[];
  placeholder: string;
  optional?: boolean;
  disabled?: boolean;
  help?: string;
  helpId?: string;
}) {
  const messageId = help ? (helpId ?? id + '-help') : undefined;
  return <div className="field-group">
    <label htmlFor={id}>{label}{optional && <span className="optional-field">Optional</span>}</label>
    <div className="select-wrap"><select id={id} value={value} onChange={(event) => onChange(event.target.value)} disabled={disabled} aria-describedby={messageId}>
      <option value="">{placeholder}</option>{options.map((option) => <option key={option} value={option}>{option}</option>)}
    </select><ChevronRight className="select-chevron" size={18} aria-hidden="true" /></div>
    {help && <p className="field-help" id={messageId}>{help}</p>}
  </div>;
}

function ReviewView({
  answers,
  onEdit,
  onClear,
  onBack,
  onSearch,
}: {
  answers: UserProfileAnswers;
  onEdit: (step: number) => void;
  onClear: () => void;
  onBack: () => void;
  onSearch: () => void;
}) {
  const rows = [
    { step: 1, title: 'Location', items: [['State', answers.state], ['District', answers.district]] },
    { step: 2, title: 'About you', items: [['Age range', answers.ageRange], ['Occupation', answers.occupation]] },
    { step: 3, title: 'Income', items: [['Yearly household income', answers.householdIncomeRange]] },
  ];
  return <div className="page flow-page review-page">
    <button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Back to income</button>
    <div className="flow-layout">
      <div className="flow-main">
        <Progress step={4} />
        <div className="flow-title-block"><p className="eyebrow eyebrow-small">Step 4 of 4</p><h1>Review your answers</h1><p>Check the details or edit any answer before exploring examples.</p></div>
        <div className="answer-list">
          {rows.map((row) => <section className="answer-section" key={row.title}>
            <div className="answer-heading"><h2>{row.title}</h2><button className="text-link" onClick={() => onEdit(row.step)} aria-label={'Edit ' + row.title.toLowerCase()}>Edit <ArrowRight size={15} /></button></div>
            {row.items.map(([label, value]) => <div className="answer-row" key={label}><span>{label}</span><strong>{value || <span className="muted-answer">Skipped</span>}</strong></div>)}
          </section>)}
        </div>
        <div className="review-actions">
          <button className="button button-primary button-large" onClick={onSearch}>See possible matches <ArrowRight size={18} /></button>
          <button className="button button-quiet" onClick={onClear}><X size={16} /> Clear answers</button>
        </div>
      </div>
      <aside className="flow-aside review-aside"><div className="aside-mark"><ShieldCheck size={25} /></div><h2>Your answers help find records</h2><p>They are sent to the SchemeSaathi backend for matching. They are not sent to an agency or used to decide eligibility.</p><div className="aside-divider" /><p className="aside-footnote">Skipped answers stay unknown.</p></aside>
    </div>
  </div>;
}

function MatchesView({
  results,
  query,
  category,
  onQueryChange,
  onCategoryChange,
  onSearch,
  onRetry,
  onReview,
  onClearFilters,
  onDetails,
  onSource,
  onRestart,
}: {
  results: ResultsState;
  query: string;
  category: SchemeCategory | null;
  onQueryChange: (value: string) => void;
  onCategoryChange: (value: SchemeCategory | null) => void;
  onSearch: () => void;
  onRetry: () => void;
  onReview: () => void;
  onClearFilters: () => void;
  onDetails: (match: SchemeMatch) => void;
  onSource: (scheme: Scheme) => void;
  onRestart: () => void;
}) {
  return <div className="page matches-page">
    <div className="matches-topline"><p className="eyebrow eyebrow-small">Possible matches</p><div className="matches-top-actions"><button className="text-link" onClick={onReview}><ListChecks size={16} /> Review answers</button><button className="text-link muted-link" onClick={onRestart}>Start over</button></div></div>
    <div className="matches-heading"><div><h1>Possible support to explore</h1><p>These records are not an eligibility decision. Check every current requirement with its official department.</p></div></div>
    <div className="results-filter-panel">
      <form className="search-form results-search" onSubmit={(event) => { event.preventDefault(); onSearch(); }}>
        <label htmlFor="results-search">Search these examples</label>
        <div className="input-with-icon"><Search size={18} /><input id="results-search" value={query} onChange={(event) => onQueryChange(event.target.value)} placeholder="Search by need or topic" /></div>
      </form>
      <div className="field-group results-category"><label htmlFor="results-category">Topic</label><div className="select-wrap"><select id="results-category" value={category ?? ''} onChange={(event) => onCategoryChange((event.target.value || null) as SchemeCategory | null)}><option value="">All topics</option>{CATEGORIES.map(({ id }) => <option value={id} key={id}>{CATEGORY_LABELS[id]}</option>)}</select><ChevronRight className="select-chevron" size={18} /></div></div>
      <button className="button button-primary filter-apply" onClick={onSearch}>Apply filters <ArrowRight size={16} /></button>
      <button className="button button-subtle clear-filter" onClick={onClearFilters}><X size={15} /> Clear</button>
    </div>
    {results.status === 'loading' && <div className="results-state loading-state" role="status" aria-live="polite"><div className="loading-spinner" /><p className="eyebrow eyebrow-small">Please wait</p><h2>Finding possible matches</h2><p>We’re checking published scheme records.</p><div className="skeleton-card" /><div className="skeleton-card short" /></div>}
    {results.status === 'error' && <div className="results-state error-state" role="alert"><span className="state-icon state-icon-warn"><CircleAlert size={24} /></span><p className="eyebrow eyebrow-small">Connection issue</p><h2>We couldn’t load schemes</h2><p>{results.message} You can retry without answering again.</p><div className="state-actions"><button className="button button-primary" onClick={onRetry}><RotateCw size={17} /> Try again</button><button className="button button-outline" onClick={onReview}>Review answers</button></div></div>}
    {results.status === 'empty' && <div className="results-state empty-state"><span className="state-icon state-icon-info"><Search size={24} /></span><p className="eyebrow eyebrow-small">Your search</p><h2>No schemes found</h2><p>Try a broader search or remove a filter. An empty list does not mean you are ineligible for support.</p><div className="state-actions"><button className="button button-primary" onClick={onReview}>Change answers</button><button className="button button-outline" onClick={onClearFilters}>Clear all filters</button></div></div>}
    {results.status === 'matches' && <>
      <p className="result-count"><span className="count-dot" /> {results.matches.length} {results.matches.length === 1 ? 'scheme record' : 'scheme records'} <span className="count-note">· Published and source verified</span></p>
      <div className="scheme-grid">{results.matches.map((match) => <SchemeCard key={match.scheme.id} match={match} onDetails={() => onDetails(match)} onSource={() => onSource(match.scheme)} />)}</div>
      <div className="results-disclaimer"><ShieldCheck size={19} /><p><strong>Only the department can decide eligibility.</strong> Confirm details, documents and application dates on a verified official source.</p></div>
    </>}
    {results.status === 'idle' && <div className="results-state empty-state"><span className="state-icon state-icon-info"><Search size={24} /></span><h2>Explore possible schemes</h2><p>Apply a topic or search to see published scheme records.</p><button className="button button-primary" onClick={onSearch}>Show schemes <ArrowRight size={17} /></button></div>}
  </div>;
}

function SchemeCard({ match, onDetails, onSource }: { match: SchemeMatch; onDetails: () => void; onSource: () => void }) {
  const { scheme } = match;
  const { icon: Icon } = CATEGORIES.find((item) => item.id === scheme.category) ?? CATEGORIES[0];
  return <article className="scheme-card">
    <div className="scheme-card-top"><span className={'scheme-category-icon category-' + scheme.category}><Icon size={20} /></span><span className="demo-badge"><span /> Verified record</span></div>
    <p className="scheme-department">{scheme.department}</p>
    <h2>{scheme.name}</h2>
    <p className="scheme-summary">{scheme.benefitSummary}</p>
    <div className="card-explanation"><span><Info size={16} /></span><div><strong>Why it appeared</strong><p>{match.reason}</p></div></div>
    <div className="card-check"><span><ListChecks size={16} /></span><div><strong>What to check</strong><p>{match.whatToCheck}</p></div></div>
    <SourceBadge status={scheme.source.status} lastChecked={scheme.source.lastChecked} />
    <div className="card-actions"><button className="button button-primary" onClick={onDetails}>View details <ArrowRight size={16} /></button><button className="button button-outline" onClick={onSource}>Official source <ExternalLink size={15} /></button></div>
  </article>;
}

function SourceBadge({ status, lastChecked }: { status: SourceStatus; lastChecked?: string }) {
  const label = status === 'verified' ? 'Verified source' : status === 'stale' ? 'Source needs review' : status === 'unavailable' ? 'Source unavailable' : 'Source unverified';
  const detail = lastChecked ? 'Last checked: ' + lastChecked : 'Last checked: not available';
  const icon = status === 'verified' ? <Check size={15} /> : <CircleAlert size={15} />;
  return <div className={'source-badge source-' + status}><span className="source-badge-icon">{icon}</span><span><strong>{label}</strong><small>{detail}</small></span></div>;
}

function DetailsView({
  scheme,
  reason,
  onBack,
  onSource,
  onReview,
}: {
  scheme: Scheme;
  reason?: string;
  onBack: () => void;
  onSource: () => void;
  onReview: () => void;
}) {
  return <div className="page details-page">
    <button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Back to possible matches</button>
    <div className="details-layout">
      <article className="details-main">
        <div className="details-kicker"><span className="demo-badge"><span /> Published scheme record</span></div>
        <p className="scheme-department">{scheme.department}</p>
        <h1>{scheme.name}</h1>
        <p className="details-lead">{scheme.benefitSummary}</p>
        {reason && <div className="details-reason"><Info size={18} /><p><strong>Why it appeared</strong><br />{reason}</p></div>}
        <DetailSection icon={<UserRound size={19} />} title="Who it may be for"><p>{scheme.intendedAudience}</p></DetailSection>
        <DetailSection icon={<BadgeCheck size={19} />} title="Possible benefits"><p>{scheme.benefitSummary}</p></DetailSection>
        <DetailSection icon={<ListChecks size={19} />} title="Eligibility"><p>{scheme.eligibility}</p></DetailSection>
        <DetailSection icon={<FileText size={19} />} title="Documents to prepare"><ul>{scheme.requiredDocuments.map((item) => <li key={item}>{item}</li>)}</ul></DetailSection>
        <DetailSection icon={<ArrowRight size={19} />} title="Application steps"><ol>{scheme.applicationSteps.map((item) => <li key={item}>{item}</li>)}</ol></DetailSection>
      </article>
      <aside className="details-aside">
        <section className="source-panel"><p className="eyebrow eyebrow-small">Official information</p><h2>Check the source before acting</h2><p>Confirm current requirements on the official department page.</p><SourceBadge status={scheme.source.status} lastChecked={scheme.source.lastChecked} /><button className="button button-primary source-panel-button" onClick={onSource}>Official source <ExternalLink size={16} /></button></section>
        <div className="eligibility-notice"><span><ShieldCheck size={20} /></span><p><strong>The government department makes the final eligibility decision.</strong> Confirm requirements with an official source before applying.</p></div>
        <button className="button button-outline review-detail" onClick={onReview}><ListChecks size={17} /> Review your answers</button>
      </aside>
    </div>
  </div>;
}

function DetailSection({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return <section className="detail-section"><span className="detail-section-icon">{icon}</span><div><h2>{title}</h2>{children}</div></section>;
}

function SourceView({
  scheme,
  previewOnly,
  onBack,
  onDetails,
  onOtherMatches,
}: {
  scheme: Scheme;
  previewOnly: boolean;
  onBack: () => void;
  onDetails: () => void;
  onOtherMatches: () => void;
}) {
  const status = scheme.source.status;
  const statusTitle = status === 'stale'
    ? 'Official source needs review'
    : status === 'verified'
      ? 'Official source is ready'
      : status === 'unverified'
        ? 'Official source not verified'
        : 'Official source unavailable';
  const statusCopy = status === 'stale'
    ? 'This preview shows how an older source could be flagged. The date and link are not supplied in this demo.'
    : status === 'verified'
      ? 'A verified government source is available for this record.'
      : 'This example has no verified link. We can’t confirm its requirements.';
  return <div className="page source-page">
    <button className="back-link" onClick={onBack}><ArrowLeft size={17} /> {previewOnly ? 'Back to help' : 'Back'}</button>
    <div className="source-content">
      <div className="source-heading-mark"><ExternalLink size={24} /></div>
      <p className="eyebrow eyebrow-small">Source information</p>
      <h1>{statusTitle}</h1>
      <p className="source-intro">{statusCopy}</p>
      {previewOnly && <p className="preview-callout"><Info size={17} /> Preview state only. It is not a real source check.</p>}
      <div className={'source-warning source-warning-' + status}>
        <span><CircleAlert size={21} /></span>
        <div><strong>{status === 'stale' ? 'Source needs an update' : status === 'verified' ? 'Use the official page' : 'Source not verified'}</strong><p>{status === 'stale' ? 'Check whether the department has published newer guidance.' : status === 'verified' ? 'Follow the linked government department guidance.' : 'Check with the department before relying on any information here.'}</p><small>{scheme.source.lastChecked ? 'Last checked: ' + scheme.source.lastChecked : 'Last checked date unavailable.'}</small></div>
      </div>
      <div className="source-final-note"><ShieldCheck size={20} /><p><strong>The government department makes the final eligibility decision.</strong> Confirm current requirements with the department.</p></div>
      <div className="source-actions">{previewOnly
        ? <button className="button button-primary" onClick={onOtherMatches}>Back to help <ArrowRight size={16} /></button>
        : <><button className="button button-primary" onClick={onDetails}>Back to details <ArrowRight size={16} /></button><button className="button button-outline" onClick={onOtherMatches}>See other matches</button></>}
      </div>
    </div>
  </div>;
}

function HelpView({
  onBack,
  onPreviewError,
  onPreviewEmpty,
  onPreviewStale,
}: {
  onBack: () => void;
  onPreviewError: () => void;
  onPreviewEmpty: () => void;
  onPreviewStale: () => void;
}) {
  return <div className="page help-page">
    <button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Back to home</button>
    <div className="help-heading"><span className="help-icon"><CircleHelp size={26} /></span><p className="eyebrow eyebrow-small">Help and privacy</p><h1>Explore at your own pace.</h1><p>SchemeSaathi helps you explore published, source-verified support records.</p></div>
    <div className="help-grid">
      <section className="help-card"><span className="help-card-icon"><Search size={19} /></span><h2>Finding schemes</h2><p>Search and filter published scheme records, review optional answers and see the official details available for each record.</p></section>
      <section className="help-card"><span className="help-card-icon"><ShieldCheck size={19} /></span><h2>Privacy</h2><p>No Aadhaar is needed. Search terms and optional answers are sent to the SchemeSaathi backend for matching. No application is submitted.</p></section>
      <section className="help-card"><span className="help-card-icon"><CircleAlert size={19} /></span><h2>Sources and eligibility</h2><p>Records link to their official sources when available. Only the issuing government department can decide eligibility.</p></section>
    </div>
    <section className="preview-tools"><div><p className="eyebrow eyebrow-small">Interface previews</p><h2>See how recovery states work</h2><p>These controls reproduce demo states. They don’t contact a service.</p></div><div className="preview-buttons"><button className="button button-outline" onClick={onPreviewEmpty}>Preview no matches</button><button className="button button-outline" onClick={onPreviewError}>Preview connection issue</button><button className="button button-outline" onClick={onPreviewStale}>Preview stale source</button></div></section>
  </div>;
}

function AccountPreview({ onBack, onReset, onSuccess }: { onBack: () => void; onReset: () => void; onSuccess: (token: string, email: string) => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage('');
    try { const session = await signIn(email.trim(), password); if (!session.access_token) throw new Error('The API did not return an access token.'); onSuccess(session.access_token, email.trim()); }
    catch (error) { setMessage(error instanceof Error ? error.message : 'Sign-in failed. Please try again.'); }
    finally { setBusy(false); }
  }
  return <div className="page account-page"><button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Back to home</button><section className="account-card"><span className="account-mark"><UserRound size={23} /></span><p className="eyebrow eyebrow-small">Optional account access</p><h1>Sign in</h1><p>Sign in with your SchemeSaathi account. You can also continue as a guest.</p><form className="field-stack" onSubmit={(event) => void submit(event)}><div className="field-group"><label htmlFor="signin-email">Email</label><input id="signin-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div><div className="field-group"><label htmlFor="signin-password">Password</label><input id="signin-password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} /></div><button className="button button-primary button-large" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'} <ArrowRight size={17} /></button></form>{message && <p role="alert" className="field-help">{message}</p>}<div className="account-divider"><span />Guest access<span /></div><button className="button button-outline button-large" onClick={onBack}>Continue without an account</button><p className="account-preview-copy"><ShieldCheck size={17} /> You can search and review possible support without signing in or using Aadhaar.</p><button className="text-link" onClick={onReset}>Forgot password? <ArrowRight size={15} /></button></section></div>;
}

function ResetPreview({ onBack, onGuest }: { onBack: () => void; onGuest: () => void }) {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage('');
    try { await requestPasswordReset(email.trim()); setMessage('If this address has an account, password reset instructions will be sent by the account provider.'); }
    catch (error) { setMessage(error instanceof Error ? error.message : 'Could not request a reset. Please try again.'); }
    finally { setBusy(false); }
  }
  return <div className="page account-page"><button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Back to sign in</button><section className="account-card"><span className="account-mark"><Wallet size={23} /></span><p className="eyebrow eyebrow-small">Account access</p><h1>Password reset</h1><p>Enter the email address for your account to request reset instructions.</p><form className="field-stack" onSubmit={(event) => void submit(event)}><div className="field-group"><label htmlFor="reset-email">Email</label><input id="reset-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div><button className="button button-primary button-large" disabled={busy}>{busy ? 'Sending request…' : 'Request reset'} <ArrowRight size={17} /></button></form>{message && <p role="status" className="field-help">{message}</p>}<div className="preview-callout"><Info size={17} /> You can explore schemes as a guest at any time.</div><button className="button button-outline button-large" onClick={onGuest}>Continue without an account</button></section></div>;
}

function MissingView({ onBack }: { onBack: () => void }) {
  return <div className="page missing-page"><span className="state-icon state-icon-info"><Search size={23} /></span><h1>That example isn’t available.</h1><p>It may have been removed from the demo.</p><button className="button button-primary" onClick={onBack}>Go back <ArrowRight size={16} /></button></div>;
}

function Footer({ onHelp }: { onHelp: () => void }) {
  return <footer className="site-footer"><div className="footer-inner"><span className="footer-brand"><span className="footer-brand-dot" />Made to make the next step clearer.</span><span className="footer-note">Published scheme records · Check official sources</span><button className="footer-help" onClick={onHelp}>Help and privacy</button></div></footer>;
}

export default App;
