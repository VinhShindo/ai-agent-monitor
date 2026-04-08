import { useEffect, useRef, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

// Use relative paths so requests go through Vite proxy (avoids canvas cross-origin taint)
const API_BASE = '';
const CHATCHAT_BASE = '/chatchat';

// ── Sprite config (mirrors sprite_config.js) ──
const SETS = [
  { src: `${CHATCHAT_BASE}/sprite_1.png`,        total: 70,  ms: 75,  cols: 10, fw: 1280, fh: 720 },
  { src: `${CHATCHAT_BASE}/sprite_3.png`,        total: 35,  ms: 150, cols: 10, fw: 1280, fh: 720 },
  { src: `${CHATCHAT_BASE}/sprite_4.png`,        total: 40,  ms: 100, cols: 10, fw: 1280, fh: 720 },
  { src: `${CHATCHAT_BASE}/sprite_thinking.png`, total: 80,  ms: 125, cols: 10, fw: 1280, fh: 720 },
];
const AUTO_SETS = [0, 1, 2]; // idle animations
const THINK_SET = 3;

type AnimState = 'idle' | 'listening' | 'thinking' | 'speaking';

interface ChatMsg { role: 'user' | 'assistant'; text: string; }

export default function VoiceChat() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login', { replace: true });
    }
  }, [isAuthenticated, navigate]);

  // ── Canvas refs ──
  const canvasRef  = useRef<HTMLCanvasElement>(null);
  const offscreen  = useRef<HTMLCanvasElement | null>(null);
  const spriteCache = useRef<(HTMLImageElement | null)[]>([null, null, null, null]);
  const frameTimer  = useRef<ReturnType<typeof setInterval> | null>(null);
  const autoIdxRef  = useRef(0);
  const animStateRef = useRef<AnimState>('idle');

  // ── Chat state ──
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [inputText, setInputText] = useState('');
  const [animState, setAnimState] = useState<AnimState>('idle');
  const [status, setStatus]   = useState('Nhấn giữ mic hoặc nhập câu hỏi để bắt đầu');
  const [isRecording, setIsRecording] = useState(false);
  const [isBusy, setIsBusy]           = useState(false);

  // ── Audio refs ──
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef   = useRef<Blob[]>([]);
  const currentAudioRef  = useRef<{ pause: () => void } | null>(null);

  // ── Sprite animation ──
  const removeWhite = useCallback((ctx: CanvasRenderingContext2D, fw: number, fh: number) => {
    const data = ctx.getImageData(0, 0, fw, fh);
    const d = data.data;
    for (let i = 0; i < d.length; i += 4) {
      const brightness = (d[i] + d[i+1] + d[i+2]) / 3;
      if (brightness > 200) {
        d[i+3] = Math.round((255 - brightness) / 55 * 255 * (1 - (brightness - 200) / 55));
        if (brightness > 245) d[i+3] = 0;
      }
    }
    ctx.putImageData(data, 0, 0);
  }, []);

  const fitCanvas = useCallback((fw: number, fh: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const scale = Math.min(window.innerWidth / fw, window.innerHeight / fh) * 0.5;
    canvas.width  = fw;
    canvas.height = fh;
    canvas.style.width  = Math.round(fw * scale) + 'px';
    canvas.style.height = Math.round(fh * scale) + 'px';
  }, []);

  const drawFrame = useCallback((setIdx: number, frameIdx: number) => {
    const canvas = canvasRef.current;
    const off = offscreen.current;
    const img = spriteCache.current[setIdx];
    if (!canvas || !off || !img) return;
    const cfg = SETS[setIdx];
    const offCtx = off.getContext('2d')!;
    const ctx = canvas.getContext('2d')!;

    offCtx.clearRect(0, 0, cfg.fw, cfg.fh);
    offCtx.drawImage(img,
      (frameIdx % cfg.cols) * cfg.fw, Math.floor(frameIdx / cfg.cols) * cfg.fh,
      cfg.fw, cfg.fh, 0, 0, cfg.fw, cfg.fh);
    removeWhite(offCtx, cfg.fw, cfg.fh);

    ctx.clearRect(0, 0, cfg.fw, cfg.fh);
    ctx.save();
    ctx.shadowColor = 'rgba(255, 240, 225, 0.5)';
    ctx.shadowBlur  = 20;
    ctx.drawImage(off, 0, 0);
    ctx.shadowBlur = 10;
    ctx.drawImage(off, 0, 0);
    ctx.shadowBlur = 0;
    ctx.drawImage(off, 0, 0);
    ctx.restore();
  }, [removeWhite]);

  const playSetOnce = useCallback((setIdx: number, onDone: () => void) => {
    if (frameTimer.current) clearInterval(frameTimer.current);
    const cfg = SETS[setIdx];
    const img = spriteCache.current[setIdx];
    if (!img) { onDone(); return; }
    fitCanvas(cfg.fw, cfg.fh);
    if (offscreen.current) { offscreen.current.width = cfg.fw; offscreen.current.height = cfg.fh; }
    let frame = 0;
    let phase: 'forward' | 'backward' = 'forward';
    drawFrame(setIdx, 0);
    frameTimer.current = setInterval(() => {
      if (phase === 'forward') {
        frame++;
        if (frame >= cfg.total - 1) { frame = cfg.total - 1; phase = 'backward'; }
      } else {
        frame--;
        if (frame <= 0) {
          frame = 0;
          drawFrame(setIdx, 0);
          clearInterval(frameTimer.current!);
          frameTimer.current = null;
          onDone();
          return;
        }
      }
      drawFrame(setIdx, frame);
    }, cfg.ms);
  }, [fitCanvas, drawFrame]);

  // ── RAF-based thinking animation (completely independent of frameTimer) ──
  const thinkingLoopRef  = useRef(false);
  const thinkingAnimRef  = useRef<number | null>(null);
  const thinkingTimerRef = useRef<ReturnType<typeof setInterval> | null>(null); // unused, keep for compat

  // Single stop-all helper — always call this before switching animations
  const stopAllAnim = useCallback(() => {
    // stop interval-based (idle/speak)
    if (frameTimer.current) { clearInterval(frameTimer.current); frameTimer.current = null; }
    // stop RAF-based (thinking)
    thinkingLoopRef.current = false;
    if (thinkingAnimRef.current) { cancelAnimationFrame(thinkingAnimRef.current); thinkingAnimRef.current = null; }
  }, []);

  const playThinking = useCallback(() => {
    stopAllAnim();
    thinkingLoopRef.current = true;

    const cfg = SETS[THINK_SET];
    const img = spriteCache.current[THINK_SET];
    if (!img) return;
    fitCanvas(cfg.fw, cfg.fh);
    if (offscreen.current) { offscreen.current.width = cfg.fw; offscreen.current.height = cfg.fh; }

    let frame = 0;
    let direction = 1;
    let lastTime = 0;
    drawFrame(THINK_SET, 0);

    const tick = (ts: number) => {
      if (!thinkingLoopRef.current) return;
      if (ts - lastTime >= cfg.ms) {
        lastTime = ts;
        frame += direction;
        if (frame >= cfg.total - 1) { frame = cfg.total - 1; direction = -1; }
        else if (frame <= 0)        { frame = 0;              direction =  1; }
        drawFrame(THINK_SET, frame);
      }
      thinkingAnimRef.current = requestAnimationFrame(tick);
    };
    thinkingAnimRef.current = requestAnimationFrame(tick);
  }, [fitCanvas, drawFrame, stopAllAnim]);

  const stopThinking = useCallback(() => {
    thinkingLoopRef.current = false;
    if (thinkingAnimRef.current) { cancelAnimationFrame(thinkingAnimRef.current); thinkingAnimRef.current = null; }
  }, []);

  const playNextIdle = useCallback(() => {
    if (animStateRef.current !== 'idle') return;
    autoIdxRef.current = (autoIdxRef.current + 1) % AUTO_SETS.length;
    playSetOnce(AUTO_SETS[autoIdxRef.current], playNextIdle);
  }, [playSetOnce]);

  const startIdle = useCallback(() => {
    stopAllAnim();
    animStateRef.current = 'idle';
    setAnimState('idle');
    playNextIdle();
  }, [playNextIdle, stopAllAnim]);

  // ── Load all sprites ──
  useEffect(() => {
    offscreen.current = document.createElement('canvas');
    let loaded = 0;
    SETS.forEach((cfg, i) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => {
        spriteCache.current[i] = img;
        loaded++;
        if (loaded === SETS.length) {
          startIdle();
        }
      };
      img.onerror = () => { loaded++; };
      img.src = cfg.src;
    });
    return () => {
      if (frameTimer.current) clearInterval(frameTimer.current);
      if (thinkingAnimRef.current) cancelAnimationFrame(thinkingAnimRef.current);
    };
  }, [startIdle]);

  useEffect(() => {
    const handleResize = () => {
      const cfg = SETS[autoIdxRef.current];
      fitCanvas(cfg.fw, cfg.fh);
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [fitCanvas]);

  // ── TTS ──
  const speakText = useCallback(async (text: string) => {
    const token = localStorage.getItem('access_token');
    if (!token) return;

    // Stop any playing audio
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }

    animStateRef.current = 'speaking';
    setAnimState('speaking');
    stopAllAnim(); // stop thinking RAF + any interval before speak loop
    const speakLoop = () => {
      if (animStateRef.current !== 'speaking') return;
      playSetOnce(2, speakLoop);
    };
    speakLoop();

    try {
      const resp = await fetch(`${API_BASE}/voice/tts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ text, speed: '' }),
      });

      if (!resp.ok) throw new Error('TTS error');

      const blob = await resp.blob();
      const arrayBuffer = await blob.arrayBuffer();

      const audioCtx = new AudioContext();
      const audioBuffer = await audioCtx.decodeAudioData(arrayBuffer);

      const source = audioCtx.createBufferSource();
      source.buffer = audioBuffer;
      source.playbackRate.value = 1.08;
      source.detune.value = 380; // +~4 semitones

      // Clean EQ: cut rumble, warm mids, air boost — no saturation
      const hiPass = audioCtx.createBiquadFilter();
      hiPass.type = 'highpass';
      hiPass.frequency.value = 120;

      const warmth = audioCtx.createBiquadFilter();
      warmth.type = 'peaking';
      warmth.frequency.value = 600;
      warmth.Q.value = 1.5;
      warmth.gain.value = 3;

      const presence = audioCtx.createBiquadFilter();
      presence.type = 'peaking';
      presence.frequency.value = 2800;
      presence.Q.value = 1.2;
      presence.gain.value = 2.5;

      const air = audioCtx.createBiquadFilter();
      air.type = 'highshelf';
      air.frequency.value = 6000;
      air.gain.value = 3;

      const gain = audioCtx.createGain();
      gain.gain.value = 1.1;

      source.connect(hiPass);
      hiPass.connect(warmth);
      warmth.connect(presence);
      presence.connect(air);
      air.connect(gain);
      gain.connect(audioCtx.destination);

      await new Promise<void>((resolve) => {
        source.onended = () => {
          audioCtx.close();
          currentAudioRef.current = null;
          startIdle();
          setStatus('Nhấn giữ mic hoặc nhập câu hỏi');
          resolve();
        };
        source.start();
        currentAudioRef.current = { pause: () => { try { source.stop(); } catch {} } };
      });
    } catch (e) {
      console.error('TTS error:', e);
      startIdle();
    }
  }, [playSetOnce, startIdle]);

  // ── AI chat (fast direct LLM, no multi-agent) ──
  const sendToAI = useCallback(async (userText: string) => {
    if (!userText.trim() || isBusy) return;
    const token = localStorage.getItem('access_token');
    if (!token) return;

    setIsBusy(true);
    setMessages(prev => [...prev, { role: 'user', text: userText }]);
    setInputText('');

    stopThinking();
    animStateRef.current = 'thinking';
    setAnimState('thinking');
    setStatus('Đang suy nghĩ...');
    playThinking();

    try {
      // Build history from last 6 messages for context
      const history = messages.slice(-6).map(m => ({ role: m.role, content: m.text }));

      const resp = await fetch(`${API_BASE}/voice/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ message: userText, history }),
      });
      if (!resp.ok) throw new Error('AI error');

      const data = await resp.json();
      const answer = data.answer || 'Xin lỗi, tôi không thể trả lời lúc này.';

      setMessages(prev => [...prev, { role: 'assistant', text: answer }]);
      stopThinking();
      setStatus('Đang nói...');
      await speakText(answer);
    } catch (e) {
      console.error('AI error:', e);
      stopThinking();
      setMessages(prev => [...prev, { role: 'assistant', text: 'Có lỗi xảy ra, vui lòng thử lại.' }]);
      startIdle();
      setStatus('Nhấn giữ mic hoặc nhập câu hỏi');
    } finally {
      setIsBusy(false);
    }
  }, [isBusy, messages, playThinking, speakText, startIdle, stopThinking]);

  // ── STT: hold-to-record ──
  const startRecording = useCallback(async () => {
    if (isBusy || isRecording) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      const mr = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      mr.ondataavailable = e => { if (e.data.size > 0) audioChunksRef.current.push(e.data); };
      mr.start();
      mediaRecorderRef.current = mr;
      setIsRecording(true);
      animStateRef.current = 'listening';
      setAnimState('listening');
      setStatus('Đang nghe... (thả để gửi)');
      // Use sprite_1 looping while listening
      const listenLoop = () => {
        if (animStateRef.current !== 'listening') return;
        playSetOnce(0, listenLoop);
      };
      listenLoop();
    } catch (e) {
      setStatus('Không thể truy cập microphone');
    }
  }, [isBusy, isRecording, playSetOnce]);

  const stopRecording = useCallback(() => {
    const mr = mediaRecorderRef.current;
    if (!mr || mr.state === 'inactive') return;
    mr.stop();
    mr.stream.getTracks().forEach(t => t.stop());
    mediaRecorderRef.current = null;
    setIsRecording(false);
    setStatus('Đang nhận diện giọng nói...');

    mr.onstop = async () => {
      const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
      const token = localStorage.getItem('access_token');
      if (!token) return;

      const formData = new FormData();
      formData.append('audio', blob, 'recording.webm');

      try {
        const resp = await fetch(`${API_BASE}/voice/stt`, {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` },
          body: formData,
        });
        if (!resp.ok) throw new Error('STT error');
        const data = await resp.json();
        // FPT.ai: { hypotheses: [{ utterance: "..." }], status: "0" }
        const text = data?.hypotheses?.[0]?.utterance || data?.transcript || '';
        if (text.trim()) {
          await sendToAI(text.trim());
        } else {
          setStatus('Không nhận ra được, vui lòng thử lại');
          startIdle();
        }
      } catch (e) {
        console.error('STT error:', e);
        setStatus('Lỗi nhận diện giọng nói');
        startIdle();
      }
    };
  }, [sendToAI, startIdle]);

  const handleMicDown = useCallback(() => { startRecording(); }, [startRecording]);
  const handleMicUp   = useCallback(() => { stopRecording(); },  [stopRecording]);

  const handleSend = useCallback(() => {
    if (inputText.trim()) sendToAI(inputText.trim());
  }, [inputText, sendToAI]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  }, [handleSend]);

  const handleStopSpeaking = useCallback(() => {
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }
    startIdle();
    setStatus('Nhấn giữ mic hoặc nhập câu hỏi');
  }, [startIdle]);

  if (!isAuthenticated) return null;

  const micColor = isRecording ? '#ef4444' : animState === 'speaking' ? '#f59e0b' : '#ffffff';
  const micLabel = isRecording ? 'Đang nghe...' : animState === 'speaking' ? 'Dừng' : 'Mic';

  return (
    <div style={{
      width: '100vw',
      height: '100vh',
      overflow: 'hidden',
      fontFamily: "'Segoe UI', sans-serif",
      background: '#0d1b2a',
      position: 'relative',
    }}>
      {/* Background */}
      <div style={{
        position: 'fixed', inset: 0,
        backgroundImage: `url('${CHATCHAT_BASE}/background.png')`,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        zIndex: 0,
      }} />

      {/* Gradient overlay for readability */}
      <div style={{
        position: 'fixed', inset: 0, zIndex: 1,
        background: 'linear-gradient(to bottom, rgba(0,0,0,0.25) 0%, transparent 40%, rgba(0,0,0,0.5) 100%)',
      }} />

      {/* Character + shadow */}
      <div style={{
        position: 'fixed', bottom: 0, left: '50%',
        transform: 'translateX(-50%)',
        zIndex: 2,
        display: 'flex', flexDirection: 'column', alignItems: 'center',
      }}>
        <canvas ref={canvasRef} style={{ display: 'block' }} />
        <div style={{
          width: '55%', height: 18,
          background: 'radial-gradient(ellipse, rgba(0,0,0,0.4) 0%, transparent 75%)',
          borderRadius: '50%', marginTop: -10, flexShrink: 0,
        }} />
      </div>

      {/* ── Back button ── */}
      <button
        onClick={() => navigate(-1)}
        style={{
          position: 'fixed', top: 14, left: 14, zIndex: 20,
          background: 'rgba(0,0,0,0.55)', color: '#fff',
          border: '1px solid rgba(255,255,255,0.2)',
          padding: '8px 18px', borderRadius: 8,
          cursor: 'pointer', fontSize: '0.85rem',
          backdropFilter: 'blur(8px)',
        }}
      >← Quay lại</button>

      {/* ── Title ── */}
      <div style={{
        position: 'fixed', top: 14, left: '50%', transform: 'translateX(-50%)',
        zIndex: 20, color: 'rgba(255,255,255,0.9)',
        fontSize: '1rem', fontWeight: 600, letterSpacing: 1,
        background: 'rgba(0,0,0,0.4)', backdropFilter: 'blur(8px)',
        padding: '8px 24px', borderRadius: 20,
        border: '1px solid rgba(255,255,255,0.15)',
      }}>
        Lion — Trợ lý AI Đại học Đại Nam
      </div>

      {/* ── Chat history (scrollable, top-right panel) ── */}
      <div style={{
        position: 'fixed', top: 60, right: 14,
        width: 340, maxHeight: 'calc(100vh - 160px)',
        overflowY: 'auto', zIndex: 20,
        display: 'flex', flexDirection: 'column', gap: 8,
        paddingBottom: 8,
      }}>
        {messages.map((m, i) => (
          <div key={i} style={{
            display: 'flex',
            justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start',
          }}>
            <div style={{
              maxWidth: '85%',
              background: m.role === 'user'
                ? 'rgba(59, 130, 246, 0.85)'
                : 'rgba(0, 0, 0, 0.65)',
              color: '#fff',
              borderRadius: m.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
              padding: '10px 14px',
              fontSize: '0.85rem',
              lineHeight: 1.5,
              backdropFilter: 'blur(8px)',
              border: '1px solid rgba(255,255,255,0.1)',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
            }}>
              {m.text}
            </div>
          </div>
        ))}
      </div>

      {/* ── Status hint ── */}
      <div style={{
        position: 'fixed', bottom: 20, left: '50%',
        transform: 'translateX(-50%)',
        zIndex: 20,
        background: 'rgba(0,0,0,0.55)',
        color: 'rgba(255,255,255,0.9)',
        padding: '8px 24px', borderRadius: 20,
        fontSize: '0.82rem', letterSpacing: 0.3,
        backdropFilter: 'blur(10px)',
        border: '1px solid rgba(255,255,255,0.1)',
        whiteSpace: 'nowrap',
        pointerEvents: 'none',
      }}>
        {status}
      </div>

      {/* ── Input bar ── */}
      <div style={{
        position: 'fixed', bottom: 14, right: 14,
        zIndex: 20,
        display: 'flex', alignItems: 'center', gap: 8,
        background: 'rgba(0,0,0,0.55)',
        backdropFilter: 'blur(12px)',
        border: '1px solid rgba(255,255,255,0.18)',
        borderRadius: 30, padding: '6px 10px',
        width: 340,
      }}>
        <input
          value={inputText}
          onChange={e => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Nhập câu hỏi..."
          disabled={isBusy || isRecording}
          style={{
            flex: 1, background: 'transparent', border: 'none',
            outline: 'none', color: '#fff', fontSize: '0.9rem',
            padding: '4px 8px',
          }}
        />
        {/* Send button */}
        <button
          onClick={handleSend}
          disabled={!inputText.trim() || isBusy}
          style={{
            width: 36, height: 36, borderRadius: '50%',
            background: inputText.trim() && !isBusy ? 'rgba(59,130,246,0.8)' : 'rgba(255,255,255,0.15)',
            border: 'none', cursor: inputText.trim() && !isBusy ? 'pointer' : 'default',
            color: '#fff', fontSize: 15, display: 'flex', alignItems: 'center', justifyContent: 'center',
            transition: 'background 0.15s',
          }}
          title="Gửi (Enter)"
        >Gửi</button>
        {/* Mic button */}
        <button
          onMouseDown={handleMicDown}  onMouseUp={handleMicUp}
          onTouchStart={handleMicDown} onTouchEnd={handleMicUp}
          onClick={animState === 'speaking' ? handleStopSpeaking : undefined}
          disabled={isBusy && !isRecording && animState !== 'speaking'}
          style={{
            width: 46, height: 46, borderRadius: '50%',
            background: isRecording ? 'rgba(239,68,68,0.8)'
              : animState === 'speaking' ? 'rgba(245,158,11,0.8)'
              : 'rgba(0,0,0,0.65)',
            border: `1px solid ${micColor}55`,
            cursor: 'pointer', color: '#fff',
            fontSize: 19, display: 'flex', alignItems: 'center', justifyContent: 'center',
            transition: 'background 0.15s',
            userSelect: 'none',
          }}
          title={isRecording ? 'Thả để gửi' : animState === 'speaking' ? 'Nhấn để dừng' : 'Nhấn giữ để nói'}
        >{micLabel}</button>
      </div>
    </div>
  );
}
