/**
 * NyaayPath — useLanguage hook
 *
 * Thin, named re-export of the LanguageContext hook.
 * Prefer importing from here rather than directly from LanguageContext.jsx
 * to keep component imports clean and consistent.
 *
 * @example
 *   import { useLanguage } from '../hooks/useLanguage';
 *   const { t, language, setLanguage } = useLanguage();
 */

export { useLanguageContext as useLanguage } from '../context/LanguageContext';
