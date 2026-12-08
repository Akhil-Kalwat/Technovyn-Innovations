(function(){
'use strict';

const menuToggle = document.querySelector('[data-menu-toggle]');
const navigation = document.querySelector('[data-navigation]');
const siteHeader = document.querySelector('[data-header]');
const dropdowns = document.querySelectorAll('.nav-dropdown');

if (menuToggle && navigation) {
    const closeNavigation = () => {
        menuToggle.setAttribute('aria-expanded', 'false');
        navigation.classList.remove('is-open');
        dropdowns.forEach((dropdown) => {
            dropdown.open = false;
        });
    };

    // Collapse the mobile menu when the viewport grows into the desktop layout.
    window.matchMedia('(min-width: 1025px)').addEventListener('change', (event) => {
        if (event.matches) {
            closeNavigation();
        }
    });

    menuToggle.addEventListener('click', () => {
        const isExpanded = menuToggle.getAttribute('aria-expanded') === 'true';

        menuToggle.setAttribute('aria-expanded', String(!isExpanded));
        navigation.classList.toggle('is-open', !isExpanded);
    });

    navigation.querySelectorAll('a').forEach((link) => {
        link.addEventListener('click', closeNavigation);
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            const hadOpenDropdown = [...dropdowns].some((dropdown) => dropdown.open);
            dropdowns.forEach((dropdown) => {
                dropdown.open = false;
            });

            if (menuToggle.getAttribute('aria-expanded') === 'true') {
                closeNavigation();
                menuToggle.focus();
            } else if (hadOpenDropdown) {
                menuToggle.focus();
            }
        }
    });

    document.addEventListener('click', (event) => {
        if (!siteHeader?.contains(event.target)) {
            closeNavigation();
        }
    });

    dropdowns.forEach((dropdown) => {
        dropdown.addEventListener('toggle', () => {
            if (dropdown.open) {
                dropdowns.forEach((otherDropdown) => {
                    if (otherDropdown !== dropdown) {
                        otherDropdown.open = false;
                    }
                });
            }
        });
    });
}

if (siteHeader) {
    const updateHeader = () => siteHeader.classList.toggle('is-scrolled', window.scrollY > 12);

    updateHeader();
    window.addEventListener('scroll', updateHeader, { passive: true });
}

/* Theme toggle: Bright / Dark (Obsidian), persisted in localStorage under 'tv-theme'. */
(() => {
    const root = document.documentElement;
    const buttons = document.querySelectorAll('[data-theme-toggle]');
    const meta = document.querySelector('meta[name="theme-color"]');
    const apply = (theme, persist) => {
        root.setAttribute('data-theme', theme);
        if (meta) { meta.setAttribute('content', theme === 'light' ? '#F4F8FC' : '#0B0F19'); }
        buttons.forEach((b) => {
            b.setAttribute('aria-pressed', String(theme === 'dark'));
            b.setAttribute('aria-label', theme === 'dark' ? 'Dark mode on. Switch to bright mode' : 'Bright mode on. Switch to dark mode');
            const label = b.querySelector('[data-theme-label]');
            if (label) { label.textContent = theme === 'dark' ? 'Dark mode' : 'Bright mode'; }
        });
        if (persist) { try { localStorage.setItem('tv-theme', theme); } catch (error) { /* storage blocked: the choice lasts for this page only */ } }
    };
    apply(root.getAttribute('data-theme') === 'light' ? 'light' : 'dark', false);
    buttons.forEach((b) => b.addEventListener('click', () => apply(root.getAttribute('data-theme') === 'light' ? 'dark' : 'light', true)));
    window.addEventListener('storage', (event) => { if (event.key === 'tv-theme' && (event.newValue === 'light' || event.newValue === 'dark')) { apply(event.newValue, false); } });
})();

/* Office map switcher: each office button points the embedded map at that office's resolved pin. */
document.querySelectorAll('[data-loc-item]').forEach((item) => {
    item.querySelector('[data-loc-select]')?.addEventListener('click', () => {
        const wrap = item.closest('.loc-layout');
        wrap.querySelectorAll('[data-loc-item]').forEach((other) => {
            other.classList.toggle('is-active', other === item);
            other.querySelector('[data-loc-select]')?.setAttribute('aria-pressed', String(other === item));
        });
        const frame = wrap.querySelector('[data-loc-frame]');
        if (frame && frame.getAttribute('src') !== item.dataset.embed) { frame.setAttribute('src', item.dataset.embed); }
        const pin = wrap.querySelector('[data-loc-pin]');
        if (pin) { pin.textContent = item.dataset.label; }
    });
});

const revealItems = document.querySelectorAll('.reveal');

if (revealItems.length && 'IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.documentElement.classList.add('motion-ready');

    const revealObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add('is-visible');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12, rootMargin: '0px 0px -24px 0px' });

    revealItems.forEach((item) => revealObserver.observe(item));
}

document.querySelector('[data-back-to-top]')?.addEventListener('click', (event) => {
    event.preventDefault();
    window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
});

/**
 * Client-side validation and submit-state handling for the Contact Us enquiry form.
 *
 * Rules mirror App\Http\Requests\StoreEnquiryRequest so the browser never rejects
 * something the server would accept. The server remains the source of truth;
 * this only gives faster, friendlier feedback.
 */

const MAX_LENGTH = {
    full_name: 255,
    business_email: 255,
    company_name: 255,
    country: 100,
    phone: 40,
    pms_name: 255,
    message: 5000,
};

const MESSAGE_MIN_LENGTH = 10;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/;
const PHONE_ALLOWED_PATTERN = /^\+?[\d\s().-]+$/;

const FIELD_LABELS = {
    rating: 'a rating',
    full_name: 'your full name',
    business_email: 'your business email',
    company_name: 'your company name',
    country: 'your country',
    phone: 'a phone or WhatsApp number',
    product_interest: 'a product',
    enquiry_type: 'an enquiry type',
    message: 'a message',
};

/**
 * @param {HTMLInputElement|HTMLSelectElement|HTMLTextAreaElement} field
 * @returns {string} An error message, or an empty string when the value is valid.
 */
const validateField = (field) => {
    const name = field.name;
    const value = field.value.trim();

    if (field.required && value === '') {
        const isChoice = field.tagName === 'SELECT';

        return `Please ${isChoice ? 'select' : 'enter'} ${FIELD_LABELS[name] ?? 'a value'}.`;
    }

    if (value === '') {
        return '';
    }

    if (MAX_LENGTH[name] && value.length > MAX_LENGTH[name]) {
        return `Please keep this under ${MAX_LENGTH[name]} characters.`;
    }

    if (name === 'business_email' && !EMAIL_PATTERN.test(value)) {
        return 'Enter a valid email address, for example name@company.com.';
    }

    if (name === 'phone') {
        const digitCount = value.replace(/\D/g, '').length;

        if (!PHONE_ALLOWED_PATTERN.test(value) || digitCount < 7 || digitCount > 15) {
            return 'Enter a valid phone number with 7 to 15 digits, including country code if possible.';
        }
    }

    if (name === 'message' && value.length < MESSAGE_MIN_LENGTH) {
        return `Please write at least ${MESSAGE_MIN_LENGTH} characters so we can help.`;
    }

    return '';
};

const initEnquiryForm = (form) => {
    const submitButton = form.querySelector('[data-submit-button]');
    const buttonLabel = form.querySelector('[data-button-label]');
    const formAlert = form.querySelector('[data-form-alert]');
    const defaultLabel = buttonLabel?.textContent ?? 'Send enquiry';
    const fields = [...form.querySelectorAll('input[name], select[name], textarea[name]')]
        .filter((field) => !['hidden', 'radio', 'checkbox'].includes(field.type) && field.name !== 'website');

    const errorElementFor = (field) => {
        const id = `${field.name}-error`;
        let element = form.querySelector(`#${id}`);

        if (!element) {
            element = document.createElement('small');
            element.id = id;
            field.closest('label')?.append(element);
        }

        return element;
    };

    const setError = (field, message) => {
        const element = errorElementFor(field);

        element.textContent = message;
        element.hidden = message === '';
        field.classList.toggle('is-invalid', message !== '');

        if (message) {
            field.setAttribute('aria-invalid', 'true');
        } else {
            field.removeAttribute('aria-invalid');
        }

        return message === '';
    };

    const setLoading = (isLoading) => {
        if (!submitButton) {
            return;
        }

        submitButton.classList.toggle('is-loading', isLoading);
        submitButton.disabled = isLoading;
        submitButton.setAttribute('aria-busy', String(isLoading));

        if (buttonLabel) {
            buttonLabel.textContent = isLoading ? 'Sending…' : defaultLabel;
        }
    };

    const showAlert = (message) => {
        if (!formAlert) {
            return;
        }

        formAlert.textContent = message;
        formAlert.hidden = message === '';
    };

    fields.forEach((field) => {
        // Validate on leaving a field, then keep it live once it has been flagged.
        field.addEventListener('blur', () => {
            if (field.value.trim() !== '' || field.classList.contains('is-invalid')) {
                setError(field, validateField(field));
            }
        });

        const clearWhenFixed = () => {
            if (field.classList.contains('is-invalid')) {
                setError(field, validateField(field));
            }
        };

        field.addEventListener('input', clearWhenFixed);
        field.addEventListener('change', clearWhenFixed);
    });

    form.addEventListener('submit', (event) => {
        if (form.dataset.submitting === 'true') {
            event.preventDefault();

            return;
        }

        const invalidFields = fields.filter((field) => !setError(field, validateField(field)));

        if (invalidFields.length > 0) {
            event.preventDefault();
            showAlert(
                invalidFields.length === 1
                    ? 'Please fix the highlighted field and try again.'
                    : `Please fix the ${invalidFields.length} highlighted fields and try again.`,
            );
            invalidFields[0].focus();

            return;
        }

        if (form.hasAttribute('data-needs-rating') && !form.querySelector('input[name="rating"]:checked')) {
            event.preventDefault();
            showAlert('Please choose a star rating before sending.');
            form.querySelector('input[name="rating"]')?.focus();

            return;
        }

        showAlert('');
        form.dataset.submitting = 'true';
        setLoading(true);
    });

    // Restore the button if the page is restored from the back/forward cache.
    window.addEventListener('pageshow', (event) => {
        if (event.persisted) {
            delete form.dataset.submitting;
            setLoading(false);
        }
    });
};

document.querySelectorAll('[data-enquiry-form]').forEach(initEnquiryForm);

})();
