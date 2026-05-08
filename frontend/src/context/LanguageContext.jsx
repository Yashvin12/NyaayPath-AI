/**
 * NyaayPath — Language Context
 *
 * Provides static UI localization across the app.
 * Manages: language state, localStorage persistence, t() resolver.
 *
 * ARCHITECTURE NOTE:
 * This context handles ONLY static labels (UI strings, legal headings,
 * buttons). Dynamic AI chatbot responses are handled server-side via
 * language-aware prompting. Document generation is always in English.
 *
 * Supported languages: en (English), hi (Hindi)
 * Extendable: add new locale JSON + entry in SUPPORTED_LANGUAGES.
 */

import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import enLocale from '../locales/en.json';
import hiLocale from '../locales/hi.json';

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
export const SUPPORTED_LANGUAGES = {
  en: { label: 'English', nativeLabel: 'English', locale: enLocale },
  hi: { label: 'Hindi', nativeLabel: 'हिन्दी', locale: hiLocale },
};

const DEFAULT_LANGUAGE = 'en';
const STORAGE_KEY = 'nyaaypath_lang';

// ---------------------------------------------------------------------------
// Context
// ---------------------------------------------------------------------------
const LanguageContext = createContext(null);

// ---------------------------------------------------------------------------
// Resolver — dot-notation key lookup with English fallback
// ---------------------------------------------------------------------------
function resolveKey(locale, fallbackLocale, key) {
  const keys = key.split('.');
  let result = locale;
  for (const k of keys) {
    if (result && typeof result === 'object' && k in result) {
      result = result[k];
    } else {
      // Key missing in active locale — silently fall back to English
      let fallback = fallbackLocale;
      for (const fk of keys) {
        if (fallback && typeof fallback === 'object' && fk in fallback) {
          fallback = fallback[fk];
        } else {
          return key; // Key not in English either — return raw key as-is
        }
      }
      return typeof fallback === 'string' ? fallback : key;
    }
  }
  return typeof result === 'string' ? result : key;
}

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------
export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => {
    // Initialise from localStorage on mount
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored && stored in SUPPORTED_LANGUAGES ? stored : DEFAULT_LANGUAGE;
  });

  // Persist to localStorage whenever language changes
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, language);
    // Set html lang attribute for screen-readers and SEO
    document.documentElement.lang = language;
  }, [language]);

  /**
   * setLanguage — public setter used by Profile page.
   * Validates that the new language is supported before switching.
   */
  const setLanguage = useCallback((lang) => {
    if (lang in SUPPORTED_LANGUAGES) {
      setLanguageState(lang);
    } else {
      console.warn(`[LanguageContext] Unsupported language "${lang}". Keeping "${language}".`);
    }
  }, [language]);

  /**
   * syncFromServer — called after login to override localStorage with the
   * user's DB-persisted preferred_language.
   * DB value takes priority over local state on authenticated sessions.
   */
  const syncFromServer = useCallback((serverLanguage) => {
    if (serverLanguage && serverLanguage in SUPPORTED_LANGUAGES) {
      setLanguageState(serverLanguage);
      localStorage.setItem(STORAGE_KEY, serverLanguage);
    }
  }, []);

  /**
   * t(key) — translate a dot-notation key against the active locale.
   * Falls back to English if the key is missing in the active locale.
   *
   * @example
   *   t('nav.home')       → "Home" (en) | "होम" (hi)
   *   t('legal.complainant') → "Complainant" | "शिकायतकर्ता"
   */
  const t = useCallback((key) => {
    const activeLocale = SUPPORTED_LANGUAGES[language]?.locale ?? enLocale;
    return resolveKey(activeLocale, enLocale, key);
  }, [language]);

  const value = {
    language,
    setLanguage,
    syncFromServer,
    t,
    supportedLanguages: SUPPORTED_LANGUAGES,
    isHindi: language === 'hi',
  };

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
}

// ---------------------------------------------------------------------------
// Hook export (also available via useLanguage.js for cleaner imports)
// ---------------------------------------------------------------------------
export function useLanguageContext() {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error('useLanguageContext must be used within a <LanguageProvider>');
  }
  return ctx;
}

export default LanguageContext;
