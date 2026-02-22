document.addEventListener('DOMContentLoaded', () => {
    // ─── Ratio Chart ────────────────────────────────────────────────────────
    const spamCount = typeof SPAM_COUNT !== 'undefined' ? SPAM_COUNT : 0;
    const hamCount = typeof HAM_COUNT !== 'undefined' ? HAM_COUNT : 0;
    const ctxCanvas = document.getElementById('ratioChart');
    const chartEmpty = document.getElementById('chartEmpty');
    let ratioChart = null;

    function buildChart(sc, hc) {
        if (ctxCanvas._chartInstance) ctxCanvas._chartInstance.destroy();
        if (sc === 0 && hc === 0) {
            chartEmpty.classList.remove('d-none');
            return;
        }
        chartEmpty.classList.add('d-none');
        const ctx = ctxCanvas.getContext('2d');
        ratioChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Safe (Ham)', 'Spam / Phishing'],
                datasets: [{
                    data: [hc, sc],
                    backgroundColor: ['rgba(46,160,67,0.8)', 'rgba(248,81,73,0.8)'],
                    borderColor: ['rgba(46,160,67,1)', 'rgba(248,81,73,1)'],
                    borderWidth: 1,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: '#c9d1d9', font: { family: "'Outfit', sans-serif", size: 12 } }
                    }
                }
            }
        });
        ctxCanvas._chartInstance = ratioChart;
    }
    buildChart(spamCount, hamCount);

    // ─── Form Submit ─────────────────────────────────────────────────────────
    const form = document.getElementById('spamForm');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const spinner = document.getElementById('loadingSpinner');
    const btnText = analyzeBtn.querySelector('.btn-text');
    const resultSection = document.getElementById('resultSection');
    const resultCard = document.getElementById('resultCard');
    const resultIcon = document.getElementById('resultIcon');
    const resultTitle = document.getElementById('resultTitle');
    const resultCategory = document.getElementById('resultCategory');
    const resultProb = document.getElementById('resultProb');
    const highlighted = document.getElementById('highlightedText');
    const urlSection = document.getElementById('urlSection');
    const urlResults = document.getElementById('urlResults');
    const emailInput = document.getElementById('emailText');

    // Category colors
    const CATEGORY_COLORS = {
        'Lottery Scam': 'bg-warning text-dark',
        'Financial Fraud': 'bg-danger',
        'Pharmacy Spam': 'bg-info text-dark',
        'Promotion': 'bg-primary',
        'Phishing': 'bg-purple',
        'General Spam': 'bg-secondary',
        'N/A': 'bg-success',
    };

    let currentSpam = spamCount;
    let currentHam = hamCount;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const message = emailInput.value.trim();
        if (!message) return;

        // Loading state
        analyzeBtn.disabled = true;
        btnText.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin me-2"></i>Scanning...';
        spinner.classList.remove('d-none');
        resultSection.classList.add('d-none');
        urlSection.classList.add('d-none');
        resultCard.className = 'glass-card result-box p-4 h-100 text-center d-flex flex-column justify-content-center align-items-center';

        try {
            const res = await fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            });
            const data = await res.json();

            // ── Verdict card ───────────────────────────────────────────────
            resultSection.classList.remove('d-none');
            const verdict = data.prediction; // Safe | Spam | Phishing

            if (verdict === 'Safe') {
                resultCard.classList.add('ham-res');
                resultIcon.innerHTML = '<i class="fa-solid fa-shield-check text-success"></i>';
                resultTitle.textContent = 'Safe Email';
                resultTitle.className = 'fw-bold mb-1 text-success';
                currentHam++;
            } else if (verdict === 'Phishing') {
                resultCard.classList.add('phishing-res');
                resultIcon.innerHTML = '<i class="fa-solid fa-fish-fins text-purple"></i>';
                resultTitle.textContent = 'Phishing Detected';
                resultTitle.className = 'fw-bold mb-1 text-purple';
                currentSpam++;
            } else {
                resultCard.classList.add('spam-res');
                resultIcon.innerHTML = '<i class="fa-solid fa-triangle-exclamation text-danger"></i>';
                resultTitle.textContent = 'Spam Detected';
                resultTitle.className = 'fw-bold mb-1 text-danger';
                currentSpam++;
            }

            // Category badge
            const cat = data.category || 'N/A';
            const badgeClass = CATEGORY_COLORS[cat] || 'bg-secondary';
            resultCategory.className = `badge fs-6 mt-2 ${badgeClass}`;
            resultCategory.textContent = cat;

            resultProb.innerHTML = `Spam Probability: <strong>${data.probability}%</strong>`;

            // ── Word highlighting ──────────────────────────────────────────
            const spamWords = data.spam_words || [];
            let msgHtml = message.replace(/</g, '&lt;').replace(/>/g, '&gt;');
            if (spamWords.length > 0) {
                const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
                spamWords.forEach(w => {
                    const rx = new RegExp(`\\b(${esc(w)})\\b`, 'gi');
                    msgHtml = msgHtml.replace(rx, '<span class="spam-highlight">$1</span>');
                });
            }
            highlighted.innerHTML = msgHtml.replace(/\n/g, '<br>');

            // ── URL Analysis ───────────────────────────────────────────────
            const urls = data.urls || [];
            if (urls.length > 0) {
                urlSection.classList.remove('d-none');
                urlResults.innerHTML = '';
                urls.forEach(u => {
                    const isSusp = u.suspicious;
                    const flags = (u.flags || []).join(', ') || 'None';
                    urlResults.innerHTML += `
                        <div class="url-chip ${isSusp ? 'url-danger' : 'url-safe'} d-flex align-items-start gap-3 mb-2 p-3 rounded">
                            <i class="fa-solid ${isSusp ? 'fa-link-slash text-danger' : 'fa-link text-success'} mt-1"></i>
                            <div class="overflow-hidden">
                                <div class="text-break fw-semibold" style="font-size:0.85rem">${u.url}</div>
                                <small class="text-muted">Flags: ${flags}</small>
                            </div>
                            <span class="badge ms-auto flex-shrink-0 ${isSusp ? 'bg-danger' : 'bg-success'}">${isSusp ? 'Suspicious' : 'OK'}</span>
                        </div>`;
                });
            }

            // ── Update ratio chart ─────────────────────────────────────────
            buildChart(currentSpam, currentHam);

            resultSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

        } catch (err) {
            console.error(err);
            alert('An error occurred. Please try again.');
        } finally {
            analyzeBtn.disabled = false;
            btnText.innerHTML = '<i class="fa-solid fa-shield-virus me-2"></i>Scan for Threats';
            spinner.classList.add('d-none');
        }
    });
});
