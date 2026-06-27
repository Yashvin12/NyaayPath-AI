/* ============================================
   NyaayPath — API Service Layer (Mock)
   ============================================
   Mock data and API functions. Replace with real
   backend calls when FastAPI endpoints are ready.
   ============================================ */

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const USE_MOCK = import.meta.env.VITE_USE_MOCK_DATA === 'true';

// Simulate network delay
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// 1. Session Manager
export const SessionManager = {
  getId: () => localStorage.getItem('nyaaypath_session_id'),
  setId: (id) => localStorage.setItem('nyaaypath_session_id', id),
  clear: () => localStorage.removeItem('nyaaypath_session_id')
};

// 1.1 Auth Token Manager
const getAuthToken = () => localStorage.getItem('nyaaypath_token');
const getAuthHeader = () => {
  const token = getAuthToken();
  return token ? { 'Authorization': `Bearer ${token}` } : {};
};

// 1.2 Freemium Gate
const checkFreemiumLimit = () => {
  if (getAuthToken()) return true; // Authenticated users bypass

  const attemptCount = parseInt(localStorage.getItem('nyaaypath_free_attempts') || '0', 10);
  if (attemptCount >= 1) {
    throw new Error('FREEMIUM_LIMIT_REACHED');
  }
  return true;
};
const incrementFreemiumLimit = () => {
  if (!getAuthToken()) {
    const current = parseInt(localStorage.getItem('nyaaypath_free_attempts') || '0', 10);
    localStorage.setItem('nyaaypath_free_attempts', (current + 1).toString());
  }
};

// 1.3 Auth Service
export const authService = {
  async register(name, email, password, sessionId) {
    const res = await fetch(`${API_BASE}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password, session_id: sessionId })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Registration failed');
    }
    return res.json();
  },
  async login(email, password) {
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Login failed');
    }
    return res.json();
  },
  async getMe() {
    const res = await fetch(`${API_BASE}/api/auth/me`, {
      headers: getAuthHeader()
    });
    if (!res.ok) throw new Error('Not authenticated');
    return res.json();
  }
};

// 2. Real Chat Service
const RealChatService = {
  async sendMessage(message, sessionId = null) {
    checkFreemiumLimit();
    const payload = { message };
    if (sessionId) {
      payload.session_id = sessionId;
    }

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...getAuthHeader()
        },
        body: JSON.stringify(payload)
      });
      if (!response.ok) throw new Error('API Error');
      return await response.json();
    } catch (e) {
      console.error(e);
      throw e;
    }
  },
  async submitCase(caseData) {
    checkFreemiumLimit();
    const response = await fetch(`${API_BASE}/api/cases`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeader()
      },
      body: JSON.stringify(caseData)
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `Case submission failed (HTTP ${response.status})`);
    }
    const result = await response.json();
    incrementFreemiumLimit(); // Successfully submitted
    return result;
  }
};

// 3. Mock Chat Service
const MockChatService = {
  async sendMessage(message, sessionId = null) {
    checkFreemiumLimit();
    await delay(800 + Math.random() * 1200);

    const responses = {
      default: `Based on what you've described, this appears to involve **consumer rights** under the **Consumer Protection Act, 2019**.\n\nHere's what I can tell you:\n\n📋 **Applicable Law**: Section 2(10) of CPA 2019 defines a "defect" as any fault, imperfection, or shortcoming in quality, quantity, or standard.\n\n⚖️ **Your Rights**: Under Section 35, you can file a consumer complaint seeking:\n- Refund of the amount paid\n- Replacement of the product\n- Compensation for mental agony\n\n📍 **Next Step**: I recommend we start by generating a **Legal Notice** to the company. This is usually the first step before filing a formal complaint.\n\n_This is informational guidance, not legal advice. Consider consulting a qualified advocate for advice specific to your situation._\n\nWould you like me to:\n1. **Generate a Legal Notice** for you?\n2. **Show step-by-step procedure** to file a complaint?\n3. **Ask more questions** to better understand your case?`,
    };

    return {
      session_id: sessionId || `mock_session_${Date.now()}`,
      conversation_id: `msg_${Date.now()}`,
      role: 'assistant',
      reply: responses.default,
      state: 'INTAKE',
      confidence: 0.87,
      sources: ['CPA 2019 S.2(10)', 'CPA 2019 S.35'],
      ui_hint: 'ask_input',
      collected_data: { title: "Mock Case", description: message, amount: 5000, category: "General" }
    };
  },
  async submitCase(caseData) {
    checkFreemiumLimit();
    await new Promise(resolve => setTimeout(resolve, 1000));
    incrementFreemiumLimit();
    return {
      id: Math.floor(Math.random() * 10000),
      ...caseData,
      created_at: new Date().toISOString()
    };
  }
};

// 4. Unified Export
export const chatService = USE_MOCK ? MockChatService : RealChatService;

export const sendChatMessage = chatService.sendMessage; // Expose this so existing code doesn't break entirely, but we should use chatService directly.


/* --- Mock Data --- */

export const MOCK_CASES = [
  {
    id: 'case_001',
    title: 'Defective Smartphone — Flipkart',
    status: 'in_progress',
    category: 'consumer_complaint',
    claim_amount: 15499,
    company: 'Flipkart Internet Pvt. Ltd.',
    location: 'Maharashtra',
    dateCreated: '2026-04-28',
    currentStep: 2,
    totalSteps: 6,
    jurisdiction: 'District Commission, Maharashtra',
    applicableLaw: 'Consumer Protection Act, 2019 — Section 2(10)',
  },
  {
    id: 'case_002',
    title: 'Insurance Claim Rejected — HDFC Life',
    status: 'notice_sent',
    category: 'insurance_dispute',
    claim_amount: 250000,
    company: 'HDFC Life Insurance',
    location: 'Delhi',
    dateCreated: '2026-04-15',
    currentStep: 1,
    totalSteps: 6,
    jurisdiction: 'District Commission, Delhi',
    applicableLaw: 'Consumer Protection Act, 2019 — Section 2(11)',
  },
];

export const MOCK_PROCEDURE_STEPS = [
  {
    step: 1,
    title: 'Send Legal Notice',
    description: 'Send a written notice to the company demanding resolution within 15-30 days.',
    status: 'completed',
    action: 'Generate legal notice using NyaayPath',
    deadline: 'Do this FIRST before filing complaint',
    documentsNeeded: ['Copy of invoice', 'Photos of defect'],
    canGenerate: true,
    duration: 'Wait 15-30 days for response',
  },
  {
    step: 2,
    title: 'Check if Notice Worked',
    description: 'Did the company respond and resolve your issue?',
    status: 'current',
    action: 'Wait for company response',
    deadline: '30 days from notice sent',
    documentsNeeded: [],
    canGenerate: false,
    duration: 'Up to 30 days',
  },
  {
    step: 3,
    title: 'Determine Jurisdiction',
    description: 'Based on your claim amount, identify the correct forum.',
    status: 'upcoming',
    action: 'Auto-calculated: District Commission',
    deadline: null,
    documentsNeeded: [],
    canGenerate: false,
    duration: 'Instant',
    rules: [
      'Up to ₹1 Crore → District Commission',
      '₹1 Cr to ₹10 Cr → State Commission',
      'Above ₹10 Cr → National Commission',
    ],
  },
  {
    step: 4,
    title: 'Register on eDaakhil',
    description: 'Create your account on the official e-filing portal.',
    status: 'upcoming',
    action: 'Go to edaakhil.nic.in and register',
    deadline: null,
    documentsNeeded: ['Aadhaar/PAN for verification'],
    canGenerate: false,
    duration: '15 minutes',
    link: 'https://edaakhil.nic.in',
  },
  {
    step: 5,
    title: 'File Complaint on eDaakhil',
    description: 'Upload your complaint document and pay the court fee online.',
    status: 'upcoming',
    action: 'Upload complaint + annexures + pay fee',
    deadline: 'Within 2 years of incident (Section 69, CPA 2019)',
    documentsNeeded: [
      'Complaint document (generated by NyaayPath)',
      'Supporting documents as annexures',
      'Court fee payment',
    ],
    canGenerate: true,
    duration: '30-45 minutes',
    courtFee: '₹200 (for claims ₹5-10 lakh)',
  },
  {
    step: 6,
    title: 'Track & Attend Hearing',
    description: 'After filing, you\'ll receive a case number and hearing date.',
    status: 'upcoming',
    action: 'Prepare for hearing',
    deadline: 'As per court schedule',
    documentsNeeded: ['2 copies of all documents', 'ID proof'],
    canGenerate: false,
    duration: 'Ongoing',
    tips: [
      'Dress formally',
      'Bring 2 copies of all documents',
      'Address as "Sir/Madam" not "Your Honor"',
      'State facts clearly, don\'t argue',
    ],
  },
];

export const MOCK_CHAT_SUGGESTIONS = [
  'I bought a defective phone and the seller won\'t refund',
  'My insurance claim was rejected unfairly',
  'I was overcharged by an online service',
  'My landlord won\'t return my security deposit',
  'A company is not honoring their warranty',
];

export const MOCK_INTAKE_QUESTIONS = [
  {
    id: 'problem_description',
    question: 'Tell me what happened in your own words.',
    type: 'free_text',
    placeholder: 'e.g., I bought a phone from Amazon for ₹18,000 and the screen was defective...',
    required: true,
  },
  {
    id: 'amount',
    question: 'How much money is involved? (approximate ₹ amount)',
    type: 'number',
    placeholder: 'e.g., 15000',
    required: true,
    prefix: '₹',
  },
  {
    id: 'date_of_incident',
    question: 'When did this happen? (approximate date)',
    type: 'date',
    required: true,
  },
  {
    id: 'state',
    question: 'Which state/city are you in?',
    type: 'text',
    placeholder: 'e.g., Maharashtra, Mumbai',
    required: true,
  },
  {
    id: 'relief_sought',
    question: 'What outcome do you want?',
    type: 'choice',
    options: ['Full Refund', 'Replacement', 'Compensation', 'Other'],
    required: true,
  },
  {
    id: 'evidence',
    question: 'Do you have any of these documents?',
    type: 'checklist',
    options: ['Bill/Invoice', 'Photos', 'Email/Chat screenshots', 'Warranty card', 'None of these'],
    required: true,
  },
];

/* --- API Functions --- */



export async function getCases() {
  if (USE_MOCK) {
    await delay(500);
    return MOCK_CASES;
  }

  const token = getAuthToken();
  if (!token) return [];

  try {
    const res = await fetch(`${API_BASE}/api/cases/`, {
      headers: getAuthHeader()
    });
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  } catch (e) {
    console.error("Error fetching cases:", e);
    return [];
  }
}

export async function getCaseById(caseId) {
  if (USE_MOCK) {
    await delay(400);
    return MOCK_CASES.find((c) => c.id === caseId) || null;
  }
  const token = getAuthToken();
  if (!token) return null;
  const res = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    headers: getAuthHeader()
  });
  if (!res.ok) return null;
  return res.json();
}

/**
 * Partially update a case via PATCH /api/cases/{caseId}.
 * Only the fields you pass in `updates` are changed on the server.
 * Returns the full updated CaseResponse object.
 */
export async function updateCase(caseId, updates) {
  if (USE_MOCK) {
    await delay(600);
    const c = MOCK_CASES.find((m) => m.id === caseId);
    if (c) Object.assign(c, updates);
    return c || { id: caseId, ...updates };
  }
  const res = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeader()
    },
    body: JSON.stringify(updates),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to update case');
  }
  return res.json();
}

export async function deleteCase(caseId) {
  if (USE_MOCK) {
    await delay(500);
    const index = MOCK_CASES.findIndex((c) => c.id === caseId);
    if (index > -1) MOCK_CASES.splice(index, 1);
    return true;
  }

  const res = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    method: 'DELETE',
    headers: getAuthHeader()
  });
  
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(error.detail || 'Failed to delete case');
  }
  
  return true;
}

export async function getProcedureSteps(caseId) {
  // BUG FIX: This function was always returning mock data regardless of USE_MOCK flag.
  if (USE_MOCK) {
    await delay(400);
    return MOCK_PROCEDURE_STEPS;
  }

  // Real API call via the procedure tracking endpoint
  const token = getAuthToken();
  if (!token) return MOCK_PROCEDURE_STEPS; // fallback for unauthenticated users

  try {
    const res = await fetch(`${API_BASE}/api/procedure/${caseId}/tracking`, {
      headers: getAuthHeader()
    });
    if (!res.ok) return MOCK_PROCEDURE_STEPS;
    const data = await res.json();
    // The tracking endpoint returns { steps: [...], progress: {...}, ... }
    return Array.isArray(data.steps) ? data.steps : MOCK_PROCEDURE_STEPS;
  } catch (e) {
    console.error('Error fetching procedure steps:', e);
    return MOCK_PROCEDURE_STEPS;
  }
}

export async function generateDocument(caseId, docType) {
  if (USE_MOCK) {
    await delay(2000);
    return {
      id: `doc_${Date.now()}`,
      type: docType,
      title: docType === 'complaint' ? 'Consumer Complaint' : 'Legal Notice',
      status: 'generated',
      previewUrl: null,
      content: `BEFORE THE DISTRICT CONSUMER DISPUTES REDRESSAL COMMISSION
AT Mumbai, Maharashtra

CONSUMER COMPLAINT NO. ______ OF 2026

IN THE MATTER OF:

[Complainant Name]                          ... COMPLAINANT
S/o [Father's Name]
R/o [Address]

VERSUS

Flipkart Internet Pvt. Ltd.                ... OPPOSITE PARTY
Through its Authorized Representative
At: Registered Office, Bengaluru

COMPLAINT UNDER SECTION 35 OF THE CONSUMER PROTECTION ACT, 2019

RESPECTFULLY SHOWETH:

1. FACTS OF THE CASE:
   That the Complainant purchased a Samsung Galaxy M34 smartphone from
   Flipkart Internet Pvt. Ltd. on 15.12.2025 for a sum of ₹15,499/-
   (Invoice No. OD4523789, Annexure A).

2. That within 2 days of purchase, the screen developed multiple dead
   pixels and became unresponsive to touch, rendering the device unusable.

3. That the Complainant immediately contacted the Opposite Party's
   customer support on 17.12.2025 via email (Annexure B) requesting
   a full refund under the return policy.

4. That the Opposite Party refused the refund stating the issue is
   "not covered" and directed the Complainant to the manufacturer's
   service center, thereby shirking its liability.

CAUSE OF ACTION:
The product suffers from a "defect" as defined under Section 2(10) of
the Consumer Protection Act, 2019.

RELIEF SOUGHT:
a) Full refund of ₹15,499/-
b) Compensation for mental agony: ₹10,000/-
c) Cost of litigation: ₹5,000/-

PRAYER: It is prayed that this Hon'ble Commission may be pleased to
direct the Opposite Party to provide the relief sought above.

Place: Mumbai
Date: ${new Date().toLocaleDateString('en-IN')}
                                            [Complainant Signature]`,
    };
  }

  const res = await fetch(`${API_BASE}/api/document/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeader()
    },
    body: JSON.stringify({
      case_id: String(caseId),
      doc_type: docType,
      session_id: SessionManager.getId() || null,
      data: {}
    })
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Document generation failed');
  }

  return res.json();
}

export async function submitIntake(intakeData) {
  checkFreemiumLimit();
  await delay(1500);
  incrementFreemiumLimit();
  return {
    caseId: `case_${Date.now()}`,
    analysis: {
      issueType: 'defective_product',
      applicableLaw: 'Consumer Protection Act, 2019 — Section 2(10)',
      jurisdiction: 'District Commission',
      limitationOk: true,
      daysRemaining: 680,
      courtFee: '₹200',
      confidenceScore: 0.92,
    },
  };
}
