/**
 * Chat Module — Message rendering, sending, session management
 */

const ChatModule = (() => {
    const messagesEl = () => document.getElementById('chatMessages');
    const inputEl    = () => document.getElementById('messageInput');

    // ── Render a message bubble ─────────────────────────────────────
    function renderMessage(text, sender, timestamp = null) {
        const container = messagesEl();
        const isUser = sender === 'user';
        const ts = timestamp
            ? new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            : new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        const div = document.createElement('div');
        div.className = `message ${isUser ? 'user-message' : 'bot-message'}`;

        // Avatar
        const avatar = document.createElement('div');
        avatar.className = isUser ? 'msg-avatar user-avatar-sm' : 'msg-avatar bot-avatar-sm';
        avatar.innerHTML = isUser
            ? (CURRENT_USER?.[0]?.toUpperCase() ?? 'U')
            : '<i class="bi bi-robot"></i>';

        // Content
        const content = document.createElement('div');
        content.className = 'msg-content';

        const bubble = document.createElement('div');
        bubble.className = 'msg-bubble';
        // Allow simple markdown: **bold**
        bubble.innerHTML = formatText(text);

        const timeEl = document.createElement('div');
        timeEl.className = 'msg-time';
        timeEl.textContent = ts;

        content.appendChild(bubble);
        content.appendChild(timeEl);

        if (isUser) {
            div.appendChild(content);
            div.appendChild(avatar);
        } else {
            div.appendChild(avatar);
            div.appendChild(content);
        }

        // Insert before typing indicator
        const typing = document.getElementById('typingIndicator');
        container.insertBefore(div, typing);
        scrollToBottom();
        return div;
    }

    // ── Render prediction card as a bot message ─────────────────────
    function renderPredictionCard(prediction) {
        const container = messagesEl();
        const div = document.createElement('div');
        div.className = 'message bot-message';
        div.id = 'predictionMsgCard';

        const avatar = document.createElement('div');
        avatar.className = 'msg-avatar bot-avatar-sm';
        avatar.innerHTML = '<i class="bi bi-robot"></i>';

        const content = document.createElement('div');
        content.className = 'msg-content';
        content.style.maxWidth = '85%';

        const risk = prediction.risk_level || 'Low';
        const riskClass = { Low: 'risk-low-val', Moderate: 'risk-mod-val', High: 'risk-high-val' }[risk] || 'risk-mod-val';
        const riskIcon  = { Low: '✅', Moderate: '⚠️', High: '🚨' }[risk] || '⚠️';

        const precautionItems = (prediction.precautions || []).slice(0, 4).map(p =>
            `<li>${p}</li>`
        ).join('');

        const topPreds = (prediction.top_predictions || []).slice(1, 4).map(p =>
            `<span class="symptom-tag" style="font-size:0.72rem">${p.disease} (${p.confidence}%)</span>`
        ).join('');

        content.innerHTML = `
            <div class="msg-bubble prediction-msg-card">
                <div class="pred-top">
                    <div class="pred-icon">🔬</div>
                    <div>
                        <div class="pred-title">${prediction.disease}</div>
                        <div class="pred-subtitle">AI Disease Prediction</div>
                    </div>
                </div>
                <div class="pred-stats">
                    <div class="pred-stat">
                        <div class="pred-stat-val conf-val">${prediction.confidence}%</div>
                        <div class="pred-stat-label">Confidence</div>
                    </div>
                    <div class="pred-stat">
                        <div class="pred-stat-val ${riskClass}">${riskIcon} ${risk}</div>
                        <div class="pred-stat-label">Risk Level</div>
                    </div>
                </div>
                ${topPreds ? `<div class="mb-2"><div class="section-title" style="margin-bottom:0.4rem">Other Possibilities</div><div class="symptoms-list">${topPreds}</div></div>` : ''}
                <div class="precautions-list">
                    <div class="section-title" style="margin-bottom:0.4rem"><i class="bi bi-shield-check"></i> Precautions</div>
                    <ul>${precautionItems}</ul>
                </div>
            </div>
            <div class="msg-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
        `;

        div.appendChild(avatar);
        div.appendChild(content);

        const typing = document.getElementById('typingIndicator');
        container.insertBefore(div, typing);
        scrollToBottom();
    }

    // ── Typing indicator ────────────────────────────────────────────
    function showTyping() {
        document.getElementById('typingIndicator')?.classList.remove('d-none');
        scrollToBottom();
    }
    function hideTyping() {
        document.getElementById('typingIndicator')?.classList.add('d-none');
    }

    // ── Scroll to bottom ────────────────────────────────────────────
    function scrollToBottom() {
        const el = messagesEl();
        if (el) el.scrollTop = el.scrollHeight;
    }

    // ── Format text (basic markdown) ────────────────────────────────
    function formatText(text) {
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/\n/g, '<br>');
    }

    // ── Get input text ──────────────────────────────────────────────
    function getInput() { return inputEl()?.value.trim() ?? ''; }
    function clearInput() { if (inputEl()) { inputEl().value = ''; autoResize(inputEl()); } }
    function setInput(text) { if (inputEl()) { inputEl().value = text; } }
    function focusInput() { inputEl()?.focus(); }

    return {
        renderMessage, renderPredictionCard,
        showTyping, hideTyping, scrollToBottom,
        getInput, clearInput, setInput, focusInput, formatText
    };
})();

// ── Textarea auto-resize ─────────────────────────────────────────────────────
function autoResize(el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 140) + 'px';
    const count = document.getElementById('charCount');
    if (count) count.textContent = `${el.value.length}/1000`;
}

// ── Handle keyboard input ─────────────────────────────────────────────────────
function handleKeydown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}
