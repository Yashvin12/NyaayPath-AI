/* ============================================
   NyaayPath — API Service Layer
   ============================================
   Live backend integration.
   ============================================ */

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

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
  if (getAuthToken()) return true;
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

// 2. Chat Service
export const chatService = {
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
      throw new Error(err.detail || 'Failed to submit case');
    }
    const result = await response.json();
    incrementFreemiumLimit();
    return result;
  }
};

export const sendChatMessage = chatService.sendMessage;

/* --- API Functions --- */

export async function getCases() {
  const token = getAuthToken();
  if (!token) return [];

  try {
    const res = await fetch(`${API_BASE}/api/cases`, {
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
  const token = getAuthToken();
  if (!token) return null;
  const res = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    headers: getAuthHeader()
  });
  if (!res.ok) return null;
  return res.json();
}

export async function updateCase(caseId, updates) {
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

export async function generateDocument(caseId, docType) {
  const res = await fetch(`${API_BASE}/api/documents/v2/generate`, {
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
