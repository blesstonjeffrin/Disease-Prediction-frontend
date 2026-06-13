/**
 * App Module — Main application controller
 * Orchestrates: chat, voice, language, prediction display, notifications, reports
 */

// ── State ─────────────────────────────────────────────────────────────────────
let currentLanguage = CURRENT_LANG || 'en';
let isSending = false;
let currentPrediction = INITIAL_PREDICTION || null;

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    ChatModule.focusInput();
    ChatModule.scrollToBottom();

    // Show initial prediction if any
    if (currentPrediction) {
        updateSidebarPrediction(currentPrediction);
    }

    // Check voice support
    if (!VoiceModule.isSupported()) {
        const micBtn = document.getElementById('micBtn');
        if (micBtn) {
            micBtn.title = 'Voice input not supported in this browser (use Chrome)';
            micBtn.style.opacity = '0.4';
            micBtn.style.cursor = 'not-allowed';
            micBtn.onclick = () => showToast('Voice input requires Google Chrome.', 'warning');
        }
    }

    updateLangUI(currentLanguage);
});

// ── Send Message ──────────────────────────────────────────────────────────────
async function sendMessage(textOverride = null) {
    if (isSending) return;

    const text = textOverride ?? ChatModule.getInput();
    if (!text) return;

    isSending = true;
    ChatModule.clearInput();

    // Render user message
    ChatModule.renderMessage(text, 'user');
    ChatModule.showTyping();

    // Stop TTS if running
    VoiceModule.stopSpeaking();

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, language: currentLanguage })
        });

        const data = await res.json();
        ChatModule.hideTyping();

        if (data.error) {
            ChatModule.renderMessage(`⚠️ ${data.error}`, 'bot');
            return;
        }

        // Render bot response
        ChatModule.renderMessage(data.response, 'bot');

        // Speak response (TTS)
        if (VoiceModule.isTTSSupported()) {
            VoiceModule.speak(data.response, currentLanguage);
        }

        // Update symptoms panel
        if (data.symptoms?.length) {
            updateSymptomsList(data.symptoms);
        }

        // Handle prediction result
        if (data.prediction) {
            currentPrediction = data.prediction;
            ChatModule.renderPredictionCard(data.prediction);
            updateSidebarPrediction(data.prediction);
            updatePredictionBanner(data.prediction);

            // Add to history
            addHistoryItem(data.prediction);
        }

        // Show notification (Layer 9)
        if (data.notification) {
            showRiskAlert(data.notification);
        }

    } catch (err) {
        ChatModule.hideTyping();
        ChatModule.renderMessage('⚠️ Connection error. Please check your server is running.', 'bot');
        console.error('Chat error:', err);
    } finally {
        isSending = false;
        ChatModule.focusInput();
    }
}

// ── Voice Input ───────────────────────────────────────────────────────────────
let voiceInterim = '';

function toggleVoiceInput() {
    if (VoiceModule.getIsRecording()) {
        VoiceModule.stop();
        setMicState(false);
        // Send if we have something
        const text = ChatModule.getInput();
        if (text) sendMessage();
        return;
    }

    setMicState(true);
    showVoiceStatus(true);

    VoiceModule.start(
        currentLanguage,
        (text, isFinal) => {
            ChatModule.setInput(text);
            voiceInterim = text;
            if (isFinal && text) {
                setMicState(false);
                showVoiceStatus(false);
                sendMessage(text);
                ChatModule.clearInput();
            }
        },
        () => {
            setMicState(false);
            showVoiceStatus(false);
        },
        (err) => {
            setMicState(false);
            showVoiceStatus(false);
            showToast(err, 'danger');
        }
    );
}

function setMicState(recording) {
    const btn  = document.getElementById('micBtn');
    const icon = document.getElementById('micIcon');
    if (!btn) return;
    if (recording) {
        btn.classList.add('recording');
        icon.className = 'bi bi-stop-fill';
    } else {
        btn.classList.remove('recording');
        icon.className = 'bi bi-mic-fill';
    }
}

function showVoiceStatus(show) {
    const el   = document.getElementById('voiceStatus');
    const text = document.getElementById('voiceStatusText');
    if (!el) return;
    if (show) {
        el.classList.remove('d-none');
        if (text) text.textContent = currentLanguage === 'ta' ? 'கேட்கிறேன்...' : 'Listening...';
    } else {
        el.classList.add('d-none');
    }
}

// ── Language ──────────────────────────────────────────────────────────────────
async function setLanguage(lang) {
    if (lang === currentLanguage) return;
    currentLanguage = lang;
    updateLangUI(lang);

    try {
        await fetch('/api/set-language', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ language: lang })
        });
    } catch (e) { console.warn('Language update failed:', e); }
}

function updateLangUI(lang) {
    document.getElementById('langEn')?.classList.toggle('active', lang === 'en');
    document.getElementById('langTa')?.classList.toggle('active', lang === 'ta');
    const indicator = document.getElementById('currentLang');
    if (indicator) indicator.textContent = lang === 'ta' ? 'தமிழ்' : 'EN';

    // Update textarea placeholder
    const ta = document.getElementById('messageInput');
    if (ta) {
        ta.placeholder = lang === 'ta'
            ? 'உங்கள் அறிகுறிகளை விவரிக்கவும்... (எ.கா: தலைவலி, காய்ச்சல்)'
            : 'Describe your symptoms... (e.g. I have headache and fever)';
    }
}

// ── Sidebar Updates ───────────────────────────────────────────────────────────
function updateSymptomsList(symptoms) {
    const el = document.getElementById('symptomsList');
    if (!el) return;
    el.innerHTML = symptoms.map(s =>
        `<span class="symptom-tag">${s.replace(/_/g, ' ')}</span>`
    ).join('');
}

function updateSidebarPrediction(pred) {
    const panel = document.getElementById('predictionPanel');
    if (!panel) return;

    panel.classList.remove('d-none');
    const risk = pred.risk_level || 'Low';
    const riskColors = { Low: '#10B981', Moderate: '#F59E0B', High: '#EF4444' };

    document.getElementById('predDisease').textContent    = pred.disease || '—';
    document.getElementById('predConfidence').textContent = `Confidence: ${pred.confidence}%`;
    document.getElementById('predRisk').innerHTML = `
        <span class="risk-badge-sm risk-${risk.toLowerCase()}">${risk} Risk</span>
    `;
}

function updatePredictionBanner(pred) {
    const banner = document.getElementById('predictionBanner');
    if (!banner) return;
    banner.classList.remove('d-none');

    const risk = pred.risk_level || 'Low';
    const icons = { Low: '✅', Moderate: '⚠️', High: '🚨' };

    document.getElementById('bannerIcon').textContent    = icons[risk] || '🔍';
    document.getElementById('bannerDisease').textContent = pred.disease;
    document.getElementById('bannerConf').textContent    = `${pred.confidence}% confidence`;
    document.getElementById('bannerRisk').innerHTML      = `
        <span class="risk-badge-sm risk-${risk.toLowerCase()}">${risk} Risk</span>
    `;
}

function addHistoryItem(pred) {
    const list = document.getElementById('historyList');
    if (!list) return;

    // Remove "no predictions" placeholder
    const placeholder = list.querySelector('.text-muted-sm');
    if (placeholder) placeholder.remove();

    const item = document.createElement('div');
    item.className = 'history-item';
    item.style.animation = 'fadeIn 0.4s ease';
    item.innerHTML = `
        <div class="history-disease">${pred.disease}</div>
        <div class="history-meta">
            <span class="risk-badge-sm risk-${(pred.risk_level || 'low').toLowerCase()}">${pred.risk_level}</span>
            <span class="history-conf">${pred.confidence}%</span>
        </div>
        <div class="history-date">${new Date().toLocaleDateString()}</div>
    `;
    list.prepend(item);
}

// ── Risk Alert (Layer 9) ──────────────────────────────────────────────────────
function showRiskAlert(notification) {
    const modal = document.getElementById('riskModal');
    if (!modal) return;

    const header = document.getElementById('riskModalHeader');
    const icon   = document.getElementById('riskModalIcon');
    const msg    = document.getElementById('riskModalMsg');
    const label  = document.getElementById('riskModalLabel');

    // Style by type
    const isHigh = notification.type === 'high';
    header.style.background = isHigh
        ? 'linear-gradient(135deg, rgba(239,68,68,0.2), rgba(220,38,38,0.2))'
        : 'linear-gradient(135deg, rgba(245,158,11,0.2), rgba(234,179,8,0.2))';
    header.style.borderColor = isHigh ? 'rgba(239,68,68,0.3)' : 'rgba(245,158,11,0.3)';

    icon.textContent  = isHigh ? '🚨' : '⚠️';
    label.textContent = notification.title || 'Health Alert';
    msg.textContent   = notification.message || '';

    bootstrap.Modal.getOrCreateInstance(modal).show();

    // Also speak the alert
    if (VoiceModule.isTTSSupported()) {
        setTimeout(() => VoiceModule.speak(notification.message, currentLanguage), 500);
    }
}

// ── Report Generation ─────────────────────────────────────────────────────────
async function generateReport() {
    const btn = document.getElementById('reportBtn');
    if (btn) {
        const orig = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Generating...';
        btn.disabled = true;

        try {
            const res = await fetch('/api/generate-report', { method: 'POST' });
            const data = await res.json();

            if (data.success) {
                // Show toast
                const toastEl = document.getElementById('reportToast');
                const toastBody = document.getElementById('reportToastBody');
                if (toastBody) {
                    toastBody.innerHTML = `Report ready! <a href="${data.download_url}" class="text-cyan" target="_blank">Click to download</a>`;
                }
                if (toastEl) {
                    bootstrap.Toast.getOrCreateInstance(toastEl).show();
                }
                // Auto-download programmatically via Blob to respect auth headers/standards and clean up memory
                await downloadFileFromUrl(data.download_url, data.filename || `health_report_${SESSION_ID}.pdf`);
            } else {
                showToast(data.error || 'Report generation failed. Complete symptom analysis first.', 'danger');
            }
        } catch (e) {
            showToast('Failed to generate report. Please try again.', 'danger');
        } finally {
            btn.innerHTML = orig;
            btn.disabled = false;
        }
    }
}

// ── Programmatic Blob Downloader ──────────────────────────────────────────────
async function downloadFileFromUrl(url, filename) {
    try {
        const response = await fetch(url);
        if (!response.ok) throw new Error('File download response was not ok');
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        
        // Delay revocation to prevent Chrome from aborting the download before resolving the blob
        setTimeout(() => {
            window.URL.revokeObjectURL(downloadUrl);
            a.remove();
        }, 200);
    } catch (error) {
        console.error('Programmatic download failed:', error);
        showToast('Download failed. Please try again.', 'danger');
    }
}

// ── Load Consultation Session ─────────────────────────────────────────────────
async function loadSession(sessionId) {
    VoiceModule.stopSpeaking();
    try {
        const res = await fetch(`/api/session/${sessionId}`);
        if (!res.ok) throw new Error('Session details response was not ok');
        const data = await res.json();
        
        // Highlight active session item in the list
        document.querySelectorAll('.session-item').forEach(el => {
            el.classList.toggle('active', el.getAttribute('data-session-id') === sessionId);
        });

        // Clear UI chat messages
        const msgs = document.getElementById('chatMessages');
        if (msgs) {
            const children = Array.from(msgs.children);
            children.forEach(c => {
                if (c.id !== 'welcomeMsg' && c.id !== 'typingIndicator') c.remove();
            });
        }

        // Render message logs
        if (data.history) {
            data.history.forEach(m => {
                ChatModule.renderMessage(m.message, m.sender, m.timestamp);
            });
        }

        // Render prediction result details if present
        if (data.prediction) {
            currentPrediction = data.prediction;
            updateSidebarPrediction(data.prediction);
            updatePredictionBanner(data.prediction);
        } else {
            currentPrediction = null;
            document.getElementById('predictionPanel')?.classList.add('d-none');
            document.getElementById('predictionBanner')?.classList.add('d-none');
        }
        
        // Focus chat input
        ChatModule.focusInput();
        ChatModule.scrollToBottom();
    } catch (e) {
        showToast('Failed to switch to the selected consultation.', 'danger');
        console.error('Session loading failed:', e);
    }
}

// ── New Chat ──────────────────────────────────────────────────────────────────
async function startNewChat() {
    VoiceModule.stopSpeaking();
    currentPrediction = null;

    let greeting = '';
    try {
        const res = await fetch('/chat/new', { method: 'POST' });
        const data = await res.json();
        if (data.greeting) {
            greeting = data.greeting;
        }
    } catch (e) { console.warn(e); }

    // Clear UI
    const msgs = document.getElementById('chatMessages');
    if (msgs) {
        // Keep only the welcome message and typing indicator
        const children = Array.from(msgs.children);
        children.forEach(c => {
            if (c.id !== 'welcomeMsg' && c.id !== 'typingIndicator') c.remove();
        });
    }

    // Render new greeting if returned
    if (greeting) {
        ChatModule.renderMessage(greeting, 'bot');
    }

    // Reset panels
    updateSymptomsList([]);
    document.getElementById('predictionPanel')?.classList.add('d-none');
    document.getElementById('predictionBanner')?.classList.add('d-none');

    ChatModule.focusInput();
    ChatModule.scrollToBottom();
}

// ── Sidebar Toggle ────────────────────────────────────────────────────────────
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar) sidebar.classList.toggle('open');
}

document.getElementById('sidebarToggle')?.addEventListener('click', () => {
    const sidebar = document.getElementById('sidebar');
    if (sidebar) sidebar.classList.toggle('open');
});

// ── Toast Helper ──────────────────────────────────────────────────────────────
function showToast(message, type = 'info') {
    // Create a temporary toast
    const container = document.querySelector('.toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast glass-toast show`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="toast-header">
            <i class="bi bi-${type === 'danger' ? 'exclamation-triangle' : 'info-circle'}-fill me-2" style="color:${type === 'danger' ? '#EF4444' : '#06B6D4'}"></i>
            <strong class="me-auto">Notice</strong>
            <button type="button" class="btn-close btn-close-white" onclick="this.closest('.toast').remove()"></button>
        </div>
        <div class="toast-body">${message}</div>
    `;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 5000);
}
