import { ArrowRight, Globe2, Landmark, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import {
  type CustomerLanguage,
  saveCustomerLanguage,
  startLabelForLanguage,
  supportedCustomerLanguages,
  t,
} from '../domain/language';

export function LanguageEntryPage({
  initialLanguage,
  onStart,
}: {
  initialLanguage: CustomerLanguage;
  onStart: (language: CustomerLanguage) => void;
}) {
  const [selectedLanguage, setSelectedLanguage] = useState<CustomerLanguage>(initialLanguage);

  function startService() {
    saveCustomerLanguage(selectedLanguage);
    onStart(selectedLanguage);
  }

  return (
    <section className="language-entry" id="service">
      <div className="language-entry__copy">
        <span className="service-kicker">{t(selectedLanguage, 'languageEntry.kicker')}</span>
        <h1>{t(selectedLanguage, 'languageEntry.title')}</h1>
        <p>{t(selectedLanguage, 'languageEntry.description')}</p>
        <div className="language-entry__process">
          <ShieldCheck size={17} aria-hidden="true" />
          <span>{t(selectedLanguage, 'languageEntry.process')}</span>
        </div>
      </div>

      <div className="language-entry__panel" aria-label="서비스 언어 선택">
        <div className="language-entry__panel-heading">
          <div className="language-entry__icon">
            <Globe2 size={24} aria-hidden="true" />
          </div>
          <div>
            <strong>Language</strong>
            <span>한국어 · English · 中文</span>
          </div>
        </div>

        <div className="language-entry__options" role="radiogroup" aria-label="서비스 언어">
          {supportedCustomerLanguages.map((language) => (
            <label className="language-entry__option" key={language.code}>
              <input
                type="radio"
                name="customer-language"
                value={language.code}
                checked={selectedLanguage === language.code}
                onChange={() => setSelectedLanguage(language.code)}
              />
              <span>{language.label}</span>
            </label>
          ))}
        </div>

        <p className="language-entry__security">
          <Landmark size={16} aria-hidden="true" />
          {t(selectedLanguage, 'languageEntry.security')}
        </p>

        <button className="primary-button language-entry__start" type="button" onClick={startService}>
          {startLabelForLanguage(selectedLanguage)}
          <ArrowRight size={16} aria-hidden="true" />
        </button>
      </div>
    </section>
  );
}
