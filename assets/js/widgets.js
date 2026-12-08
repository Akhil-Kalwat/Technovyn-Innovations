/**
 * Interactive widgets shared by the static bundle and the Laravel app.
 * Mount points: <div data-widget="roi|checkin|concierge" data-config='{...json...}'></div>
 * Everything runs in the browser. Nothing is sent anywhere.
 */
(function () {
    'use strict';

    const esc = (value) => String(value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const parseConfig = (el) => {
        try { return JSON.parse(el.dataset.config || '{}'); } catch (error) { return {}; }
    };
    const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    /* ---------- ROI estimator ---------- */

    const roiFields = [
        ['rooms', 'Rooms', 1, 5000, 1],
        ['occupancy', 'Average occupancy (%)', 1, 100, 1],
        ['avgStay', 'Average stay (nights)', 1, 30, 0.5],
        ['manualMinutes', 'Minutes per manual check-in', 1, 60, 1],
        ['assistedMinutes', 'Minutes per assisted check-in', 0, 60, 1],
        ['hourlyCost', 'Hourly front-desk cost', 0, 100000, 0.5],
        ['monthlyCost', 'Monthly platform cost (optional)', 0, 100000000, 100],
    ];

    /**
     * @param {Record<string, number>} v
     * @returns {{checkInsPerYear: number, hoursSaved: number, valueSaved: number, netSaved: number, paybackMonths: (number|null)}}
     */
    const calculateRoi = (v) => {
        const checkInsPerDay = (v.rooms * (v.occupancy / 100)) / Math.max(v.avgStay, 1);
        const checkInsPerYear = checkInsPerDay * 365;
        const minutesSaved = Math.max(v.manualMinutes - v.assistedMinutes, 0);
        const hoursSaved = (checkInsPerYear * minutesSaved) / 60;
        const valueSaved = hoursSaved * v.hourlyCost;
        const netSaved = valueSaved - v.monthlyCost * 12;
        const paybackMonths = v.monthlyCost > 0 && valueSaved > 0 ? (v.monthlyCost * 12) / (valueSaved / 12) : null;

        return { checkInsPerYear, hoursSaved, valueSaved, netSaved, paybackMonths };
    };

    const mountRoi = (el) => {
        const cfg = parseConfig(el);
        const state = { ...(cfg.defaults || {}) };
        const currencies = cfg.currencies || ['$'];
        const format = (n) => Math.round(n).toLocaleString();

        el.innerHTML = `
            <div class="tv-widget-grid">
                <form class="tv-fields" novalidate>
                    ${roiFields.map(([key, label, min, max, step]) => `
                        <label><span>${esc(label)}</span>
                        <input type="number" inputmode="decimal" name="${key}" min="${min}" max="${max}" step="${step}" value="${esc(state[key] ?? 0)}"></label>`).join('')}
                    <label><span>Currency</span><select name="currency">${currencies.map((c) => `<option ${c === state.currency ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></label>
                </form>
                <div class="tv-results" aria-live="polite">
                    <div class="tv-result"><small>Check-ins per year</small><strong data-out="checkIns"></strong></div>
                    <div class="tv-result"><small>Staff hours saved per year</small><strong data-out="hours"></strong></div>
                    <div class="tv-result tv-result--hero"><small>Estimated labour value per year</small><strong data-out="value"></strong></div>
                    <div class="tv-result"><small data-out="netLabel">Net of platform cost</small><strong data-out="net"></strong></div>
                    <div class="tv-bars" aria-hidden="true"><div><span>Manual</span><i data-bar="manual"></i></div><div><span>Assisted</span><i data-bar="assisted"></i></div></div>
                    <p class="tv-disclaimer">${esc(cfg.disclaimer || '')}</p>
                </div>
            </div>`;

        const form = el.querySelector('form');
        const out = (name) => el.querySelector(`[data-out="${name}"]`);
        const render = () => {
            const values = {};
            roiFields.forEach(([key, , min, max]) => {
                const raw = parseFloat(form.elements[key].value);
                const clamped = Number.isFinite(raw) ? Math.min(Math.max(raw, min), max) : min;
                values[key] = clamped;
            });
            const symbol = form.elements.currency.value;
            const r = calculateRoi(values);
            out('checkIns').textContent = format(r.checkInsPerYear);
            out('hours').textContent = format(r.hoursSaved);
            out('value').textContent = `${symbol}${format(r.valueSaved)}`;
            out('net').textContent = values.monthlyCost > 0
                ? `${symbol}${format(r.netSaved)}${r.paybackMonths ? ` · payback ≈ ${r.paybackMonths.toFixed(1)} mo` : ''}`
                : 'Enter a monthly cost to see net';
            const max = Math.max(values.manualMinutes, values.assistedMinutes, 1);
            el.querySelector('[data-bar="manual"]').style.width = `${(values.manualMinutes / max) * 100}%`;
            el.querySelector('[data-bar="assisted"]').style.width = `${(values.assistedMinutes / max) * 100}%`;
        };

        form.addEventListener('input', render);
        form.addEventListener('submit', (event) => event.preventDefault());
        render();
    };

    /* ---------- Guest check-in demo ---------- */

    const checkInSteps = ['Find booking', 'Scan ID', 'Confirm', 'Digital key'];

    const mountCheckIn = (el) => {
        const cfg = parseConfig(el);
        let step = 0;
        let timer = null;

        const sample = { ref: 'DEMO-1042', guest: 'Sample Guest', room: 'Deluxe 304', stay: '2 nights', doc: 'Passport (sample)', docNo: 'X1234567', nation: 'Sampleland' };

        const render = () => {
            const progress = checkInSteps.map((label, i) => `<li class="${i < step ? 'is-done' : ''} ${i === step ? 'is-current' : ''}"${i === step ? ' aria-current="step"' : ''}><span>${i + 1}</span>${esc(label)}</li>`).join('');
            let body = '';

            if (step === 0) {
                body = `<h3>Find your booking</h3><p>Enter a booking reference. A sample is pre-filled.</p>
                    <label class="tv-inline"><span class="sr-only">Booking reference</span><input value="${sample.ref}" aria-label="Booking reference" data-ref></label>
                    <button class="button button-primary" type="button" data-next>Look up booking <span aria-hidden="true">↗</span></button>`;
            } else if (step === 1) {
                body = `<h3>Welcome, ${esc(sample.guest)}</h3><p>${esc(sample.room)} · ${esc(sample.stay)}. Place your ID in view.</p>
                    <div class="tv-scan" data-scan><i></i><span>ID preview</span></div>
                    <div class="tv-extract" data-extract hidden>
                        <div><small>Document</small><b>${sample.doc}</b></div><div><small>Number</small><b>${sample.docNo}</b></div><div><small>Nationality</small><b>${sample.nation}</b></div>
                        <div><small>Read confidence</small><b>High (sample)</b></div>
                    </div>
                    <button class="button button-primary" type="button" data-scan-btn>Scan ID <span aria-hidden="true">↗</span></button>
                    <button class="button button-primary" type="button" data-next hidden>Details look right <span aria-hidden="true">↗</span></button>`;
            } else if (step === 2) {
                body = `<h3>Confirm and agree</h3><p>Review the details, then confirm.</p>
                    <label class="tv-check"><input type="checkbox" data-agree> I confirm these details are correct and accept the property’s registration terms (sample).</label>
                    <button class="button button-primary" type="button" data-next disabled>Complete check-in <span aria-hidden="true">↗</span></button>`;
            } else {
                const code = String(Math.floor(100000 + Math.random() * 900000));
                body = `<h3>You’re checked in</h3><p>Your digital key is ready for ${esc(sample.room)}.</p>
                    <div class="tv-key"><small>Sample access code</small><strong>${code}</strong><small>Valid for the length of the stay</small></div>
                    <button class="button button-light tv-reset" type="button" data-reset>Run it again</button>`;
            }

            el.innerHTML = `<div class="tv-flow"><ol class="tv-progress" aria-label="Check-in progress">${progress}</ol><div class="tv-pane" tabindex="-1">${body}</div><p class="tv-disclaimer">${esc(cfg.disclaimer || '')}</p></div>`;

            const pane = el.querySelector('.tv-pane');
            const next = pane.querySelector('[data-next]');
            const agree = pane.querySelector('[data-agree]');

            agree?.addEventListener('change', () => { next.disabled = !agree.checked; });
            next?.addEventListener('click', () => { step += 1; render(); el.querySelector('.tv-pane').focus({ preventScroll: true }); });
            pane.querySelector('[data-reset]')?.addEventListener('click', () => { step = 0; render(); });
            pane.querySelector('[data-scan-btn]')?.addEventListener('click', (event) => {
                const scan = pane.querySelector('[data-scan]');
                const button = event.currentTarget;
                button.disabled = true;
                scan.classList.add('is-scanning');
                clearTimeout(timer);
                timer = setTimeout(() => {
                    scan.classList.remove('is-scanning');
                    scan.classList.add('is-done');
                    pane.querySelector('[data-extract]').hidden = false;
                    button.hidden = true;
                    next.hidden = false;
                }, reduceMotion() ? 0 : 1400);
            });
        };

        render();
    };

    /* ---------- AI concierge preview ---------- */

    const mountConcierge = (el) => {
        const cfg = parseConfig(el);
        el.innerHTML = `
            <div class="tv-chat">
                <div class="tv-chat-head"><span class="tv-dot"></span> Concierge preview</div>
                <div class="tv-chat-log" role="log" aria-live="polite" aria-label="Concierge conversation"></div>
                <div class="tv-chips">${(cfg.chips || []).map((c) => `<button type="button" class="tv-chip">${esc(c)}</button>`).join('')}</div>
                <form class="tv-chat-form" novalidate><label class="sr-only" for="tv-chat-input">Ask the concierge</label><input id="tv-chat-input" autocomplete="off" maxlength="200" placeholder="Ask a guest question…"><button class="button button-primary" type="submit">Send</button></form>
                <p class="tv-disclaimer">${esc(cfg.disclaimer || '')}</p>
            </div>`;

        const log = el.querySelector('.tv-chat-log');
        const input = el.querySelector('input');
        const add = (who, text) => {
            const bubble = document.createElement('p');
            bubble.className = `tv-msg tv-msg--${who}`;
            bubble.textContent = text;
            log.appendChild(bubble);
            log.scrollTop = log.scrollHeight;

            return bubble;
        };
        const answer = (question) => {
            const q = question.toLowerCase();
            const hit = (cfg.qa || []).find((item) => item.k.some((key) => q.includes(key)));

            return hit ? hit.a : cfg.fallback;
        };
        const ask = (question) => {
            const text = question.trim();
            if (!text) { return; }
            add('guest', text);
            const typing = add('bot', '…');
            typing.classList.add('is-typing');
            setTimeout(() => { typing.classList.remove('is-typing'); typing.textContent = answer(text); log.scrollTop = log.scrollHeight; }, reduceMotion() ? 0 : 650);
        };

        add('bot', cfg.welcome || 'Hello!');
        el.querySelectorAll('.tv-chip').forEach((chip) => chip.addEventListener('click', () => ask(chip.textContent)));
        el.querySelector('form').addEventListener('submit', (event) => { event.preventDefault(); ask(input.value); input.value = ''; });
    };

    const mounts = { roi: mountRoi, checkin: mountCheckIn, concierge: mountConcierge };

    document.querySelectorAll('[data-widget]').forEach((el) => mounts[el.dataset.widget]?.(el));

    window.TechnovynWidgets = { calculateRoi };
})();
