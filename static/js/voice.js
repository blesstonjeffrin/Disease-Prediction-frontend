/**
 * Voice Processing Layer (Layer 6)
 * Web Speech API — English & Tamil (ta-IN)
 * Speech-to-Text + Text-to-Speech
 */

const VoiceModule = (() => {
    let recognition = null;
    let isRecording = false;
    let currentLang = 'en';
    const LANG_MAP = { en: 'en-US', ta: 'ta-IN' };

    // ── Speech-to-Text ─────────────────────────────────────────────
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const supported = Boolean(SpeechRecognition);

    function initRecognition(lang) {
        if (!supported) return null;
        const rec = new SpeechRecognition();
        rec.lang = LANG_MAP[lang] || 'en-US';
        rec.continuous = false;
        rec.interimResults = true;
        rec.maxAlternatives = 1;
        return rec;
    }

    function start(lang, onResult, onEnd, onError) {
        if (!supported) {
            onError?.('Speech recognition is not supported in this browser. Please use Google Chrome.');
            return;
        }
        if (isRecording) { stop(); return; }

        currentLang = lang;
        recognition = initRecognition(lang);
        isRecording = true;

        recognition.onresult = (e) => {
            let interim = '';
            let final = '';
            for (let i = e.resultIndex; i < e.results.length; i++) {
                const t = e.results[i][0].transcript;
                if (e.results[i].isFinal) final += t;
                else interim += t;
            }
            onResult?.(final || interim, Boolean(final));
        };

        recognition.onerror = (e) => {
            isRecording = false;
            const msgs = {
                'not-allowed': 'Microphone access denied. Please allow microphone access.',
                'no-speech':   'No speech detected. Please try again.',
                'network':     'Network error. Please check your connection.',
                'aborted':     null, // user cancelled
            };
            const msg = msgs[e.error] ?? `Voice error: ${e.error}`;
            if (msg) onError?.(msg);
            onEnd?.();
        };

        recognition.onend = () => {
            isRecording = false;
            onEnd?.();
        };

        recognition.start();
    }

    function stop() {
        if (recognition && isRecording) {
            recognition.stop();
            isRecording = false;
        }
    }

    function isSupported() { return supported; }
    function getIsRecording() { return isRecording; }

    // ── Text-to-Speech ─────────────────────────────────────────────
    const ttsSupported = Boolean(window.speechSynthesis);
    let currentUtterance = null;

    function speak(text, lang = 'en', onEnd = null) {
        if (!ttsSupported) return;
        window.speechSynthesis.cancel();

        // Strip markdown and HTML
        const clean = text
            .replace(/\*\*(.*?)\*\*/g, '$1')
            .replace(/\*(.*?)\*/g, '$1')
            .replace(/<[^>]+>/g, '')
            .replace(/[🔍📊⚡✅⚠️🚨🏥]/gu, '')
            .trim();

        const utterance = new SpeechSynthesisUtterance(clean);
        utterance.lang  = LANG_MAP[lang] || 'en-US';
        utterance.rate  = 0.95;
        utterance.pitch = 1.0;
        utterance.volume = 0.9;

        // Try to pick a natural voice
        const voices = window.speechSynthesis.getVoices();
        const preferred = voices.find(v =>
            v.lang.startsWith(utterance.lang.split('-')[0]) && !v.name.includes('(')
        );
        if (preferred) utterance.voice = preferred;

        utterance.onend = () => { currentUtterance = null; onEnd?.(); };
        currentUtterance = utterance;
        window.speechSynthesis.speak(utterance);
    }

    function stopSpeaking() {
        if (ttsSupported) window.speechSynthesis.cancel();
    }

    function isTTSSupported() { return ttsSupported; }

    return { start, stop, speak, stopSpeaking, isSupported, isTTSSupported, getIsRecording };
})();
