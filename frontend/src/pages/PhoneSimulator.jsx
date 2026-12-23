import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Mic, Paperclip, Phone, PhoneOff, Send } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import Sidebar from "../components/shared/Sidebar";
import { apiFetch, subscribeEvents } from "../config/api";

// Browser stand-in for Twilio: sends the same webhooks Twilio would and shows
// (and reads aloud) the TwiML reply. The backend accepts these unsigned only for
// reserved fake numbers, and sends nothing to a real phone.

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:7860";
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

const randomId = () => Math.random().toString(36).slice(2, 10);
const fakeNumber = () => `+9100000${String(Math.floor(Math.random() * 1e5)).padStart(5, "0")}`;

async function webhook(path, params) {
  // Multipart only when a file is attached.
  const Body = Object.values(params).some((value) => value instanceof File) ? FormData : URLSearchParams;
  const body = new Body();
  Object.entries(params).forEach(([key, value]) => body.append(key, value));
  const res = await apiFetch(`${API_BASE}/webhooks/twilio/${path}`, {
    method: "POST",
    headers: { "X-Simulator": "1" },
    body,
  });
  if (!res.ok) throw new Error(`Webhook failed (${res.status})`);
  const xml = new DOMParser().parseFromString(await res.text(), "application/xml");
  const textOf = (tag) => [...xml.getElementsByTagName(tag)].map((node) => node.textContent);
  return { say: textOf("Say"), messages: textOf("Message"), hangup: xml.getElementsByTagName("Hangup").length > 0 };
}

function speak(lines) {
  const synth = window.speechSynthesis;
  if (!synth) return;
  synth.cancel();
  lines.forEach((line) => synth.speak(new SpeechSynthesisUtterance(line)));
}

const card = { background: "#111827", border: "1px solid rgba(255,255,255,0.08)" };
const field = "w-full rounded-xl bg-black/40 border border-white/10 px-4 py-3 text-sm text-white placeholder-white/30 outline-none focus:border-blue-500/50";
const button = "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-3 text-xs font-bold text-white disabled:opacity-40";

function Transcript({ lines, empty }) {
  return (
    <div aria-live="polite" className="h-72 overflow-y-auto space-y-3 rounded-xl bg-black/40 p-4 text-sm">
      {lines.length === 0 && <p className="text-white/30">{empty}</p>}
      {lines.map((line, i) => (
        <p key={i} className={`whitespace-pre-wrap ${line.me ? "text-right text-blue-300" : "text-white/80"}`}>
          {line.text}
        </p>
      ))}
    </div>
  );
}

export default function PhoneSimulator() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const call = useRef(null);
  const [live, setLive] = useState(false);
  const [callLines, setCallLines] = useState([]);
  const [words, setWords] = useState("");
  const [channel, setChannel] = useState("whatsapp");
  const [chatLines, setChatLines] = useState([]);
  const [message, setMessage] = useState("");
  const [file, setFile] = useState(null);
  const fileInput = useRef(null);
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState(null);

  const mic = useRef(null);
  // Turn the mic off and throw away what it heard.
  const dropMic = () => {
    const recognition = mic.current;
    if (!recognition) return;
    mic.current = null;
    recognition.onresult = recognition.onend = recognition.onerror = null;
    recognition.abort();
    setListening(false);
  };

  useEffect(
    () => () => {
      window.speechSynthesis?.cancel();
      dropMic();
      call.current = null;
    },
    [],
  );

  const run = async (task) => {
    setBusy(true);
    setError(null);
    try {
      await task();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const addCall = (texts, me = false) => setCallLines((prev) => [...prev, ...texts.map((text) => ({ text, me }))]);
  const callParams = () => ({ CallSid: call.current.sid, From: call.current.from });

  const cutOff = () => {
    dropMic();
    window.speechSynthesis?.cancel();
    call.current = null;
    setLive(false);
    addCall(["Call cut by Voice Intercept."]);
  };

  // Hear about a Kill Signal from the Voice page while the call is up.
  useEffect(() => {
    if (!live) return undefined;
    return subscribeEvents(({ type, data }) => {
      if (type === "VOICE_CALL_ENDED" && data.status === "killed" && data.call_sid === call.current?.sid) {
        cutOff();
      }
    });
  }, [live]);

  const startCall = () =>
    run(async () => {
      call.current = { sid: `sim-${randomId()}`, from: fakeNumber(), startedAt: Date.now() };
      setCallLines([]);
      const { say } = await webhook("voice", callParams());
      setLive(true);
      addCall(say);
      speak(say);
    });

  const sayWords = (text) => {
    if (!text.trim() || !call.current) return;
    window.speechSynthesis?.cancel();
    addCall([text], true);
    setWords("");
    run(async () => {
      const { hangup } = await webhook("voice", { ...callParams(), SpeechResult: text });
      if (hangup) cutOff();
    });
  };

  // Click to start, click again to stop and send everything heard.
  const listen = () => {
    if (mic.current) {
      mic.current.done = true;
      return mic.current.stop();
    }
    window.speechSynthesis?.cancel();
    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.continuous = true;
    recognition.interimResults = true;
    let heard = "";
    let earlier = "";
    recognition.onresult = (event) => {
      heard = [earlier, ...Array.from(event.results, (result) => result[0].transcript)].join(" ").trim();
      setWords(heard);
    };
    recognition.onerror = (event) => {
      if (event.error === "no-speech") return;
      recognition.done = true;
      setError(`Microphone: ${event.error}`);
    };
    recognition.onend = () => {
      if (mic.current !== recognition) return;
      // The browser ends a session after a pause; only a click or a real error stops the mic.
      if (!recognition.done) {
        earlier = heard;
        return recognition.start();
      }
      mic.current = null;
      setListening(false);
      sayWords(heard);
    };
    mic.current = recognition;
    setListening(true);
    recognition.start();
  };

  const hangUp = () =>
    run(async () => {
      window.speechSynthesis?.cancel();
      dropMic();
      const { messages } = await webhook("voice/status", {
        ...callParams(),
        CallStatus: "completed",
        CallDuration: String(Math.round((Date.now() - call.current.startedAt) / 1000)),
      });
      call.current = null;
      setLive(false);
      addCall(messages.length ? messages : ["Call ended. Nothing suspicious, so no alert."]);
    });

  const sendMessage = (e) => {
    e.preventDefault();
    if (!message.trim() && !file) return;
    const body = message;
    const attachment = file;
    setMessage("");
    setFile(null);
    fileInput.current.value = "";
    const shown = [attachment && `📎 ${attachment.name}`, body].filter(Boolean).join("\n");
    setChatLines((prev) => [...prev, { text: shown, me: true }]);
    run(async () => {
      const prefix = channel === "whatsapp" ? "whatsapp:" : "";
      const { messages } = await webhook(channel, {
        From: `${prefix}+910000000001`,
        MessageSid: `sim-${randomId()}`,
        Body: body,
        NumMedia: attachment ? "1" : "0",
        ...(attachment && { Media0: attachment }),
      });
      setChatLines((prev) => [...prev, ...messages.map((text) => ({ text, me: false }))]);
    });
  };

  return (
    <div className="min-h-screen flex" style={{ background: "#080d14", fontFamily: "'Inter', sans-serif" }}>
      <Sidebar
        user={user}
        onLogout={() => {
          logout();
          navigate("/login");
        }}
      />

      <main className="flex-1 p-8" style={{ marginLeft: "230px" }}>
        <div className="max-w-5xl mx-auto">
          <h1 className="text-2xl font-bold text-white mb-2">Phone Simulator</h1>
          <p className="text-sm text-white/40 mb-8">
            Runs the Twilio call, SMS and WhatsApp flows in your browser. No real call or message is sent.
          </p>
          {error && <p role="alert" className="mb-4 text-sm text-red-400">{error}</p>}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <section className="rounded-3xl p-6 space-y-4" style={card}>
              <h2 className="text-lg font-bold text-white">Call</h2>
              <Transcript lines={callLines} empty="Start a call, then type or say what the caller says." />
              {live ? (
                <>
                  <form
                    className="flex gap-2"
                    onSubmit={(e) => {
                      e.preventDefault();
                      sayWords(words);
                    }}
                  >
                    <input className={field} aria-label="What the caller says" placeholder="e.g. Share your OTP immediately" value={words} onChange={(e) => setWords(e.target.value)} />
                    <button className={`${button} bg-blue-600`} aria-label="Send speech" disabled={busy}><Send size={16} /></button>
                  </form>
                  <div className="flex gap-2">
                    {SpeechRecognition && (
                      <button type="button" className={`${button} bg-white/10 flex-1`} onClick={listen} disabled={busy && !listening}>
                        <Mic size={16} /> {listening ? "Listening… click to send" : "Speak"}
                      </button>
                    )}
                    <button type="button" className={`${button} bg-red-600 flex-1`} onClick={hangUp} disabled={busy}>
                      <PhoneOff size={16} /> Hang up
                    </button>
                  </div>
                  <button type="button" className="text-xs text-blue-400" onClick={() => window.open("/dashboard/voice", "_blank")}>
                    Watch this call live in Voice Intercept ↗
                  </button>
                </>
              ) : (
                <button type="button" className={`${button} bg-emerald-600 w-full`} onClick={startCall} disabled={busy}>
                  <Phone size={16} /> Start call
                </button>
              )}
            </section>

            <section className="rounded-3xl p-6 space-y-4" style={card}>
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-white">Messages</h2>
                <select aria-label="Channel" className="rounded-lg bg-black/40 border border-white/10 px-3 py-1.5 text-xs text-white" value={channel} onChange={(e) => setChannel(e.target.value)}>
                  <option value="whatsapp">WhatsApp</option>
                  <option value="sms">SMS</option>
                </select>
              </div>
              <Transcript lines={chatLines} empty="Forward a suspicious message, link, photo or recording." />
              <form className="flex gap-2" onSubmit={sendMessage}>
                <input ref={fileInput} type="file" accept="image/*,audio/*,video/*" className="hidden" aria-label="Attachment" onChange={(e) => setFile(e.target.files[0] ?? null)} />
                <button type="button" className={`${button} ${file ? "bg-emerald-600" : "bg-white/10"}`} aria-label={file ? `Attached ${file.name}` : "Attach a file"} title={file?.name ?? "Attach a file"} onClick={() => fileInput.current.click()}>
                  <Paperclip size={16} />
                </button>
                <input className={field} aria-label="Message" placeholder="Paste a message or link" value={message} onChange={(e) => setMessage(e.target.value)} />
                <button className={`${button} bg-blue-600`} aria-label="Send message" disabled={busy}><Send size={16} /></button>
              </form>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}
