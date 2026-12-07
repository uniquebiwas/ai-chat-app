import { useEffect, useRef, useState } from "react";
import { Bot, Brain, FileText, History, LayoutDashboard, Mic, MicOff, Settings, UserRound, MessageSquare, Database, Upload, Trash2, Send, PhoneOff } from "lucide-react";
import { api } from "./services/api";
import type { Conversation, Document, Knowledge, Memory } from "./types";

type Page = "Dashboard" | "AI Chat" | "Voice Assistant" | "My Profile" | "Knowledge Base" | "Documents" | "Long-Term Memory" | "Conversation History" | "Settings";

function mergeSpeechText(current:string, incoming:string):string {
  const segment=incoming.trim();
  if(!segment||segment.startsWith(current)) return segment||current;
  if(current.startsWith(segment)||current.endsWith(segment)) return current;
  const previousWords=current.split(/\s+/);
  const nextWords=segment.split(/\s+/);
  for(let overlap=Math.min(previousWords.length,nextWords.length);overlap>0;overlap--){
    if(previousWords.slice(-overlap).join(" ")===nextWords.slice(0,overlap).join(" ")){
      return [...previousWords,...nextWords.slice(overlap)].join(" ");
    }
  }
  return `${current} ${segment}`;
}

const mobileNav = [
  ["Dashboard", "Home", LayoutDashboard],
  ["Voice Assistant", "Voice", Mic],
  ["Knowledge Base", "Knowledge", Brain],
  ["Long-Term Memory", "Journal", Database],
] as const;

const nav = [
  ["Dashboard", LayoutDashboard], ["AI Chat", MessageSquare], ["Voice Assistant", Mic], ["My Profile", UserRound],
  ["Knowledge Base", Brain], ["Documents", FileText], ["Long-Term Memory", Database],
  ["Conversation History", History], ["Settings", Settings],
] as const;

export default function App() {
  const [page, setPage] = useState<Page>("Dashboard");
  return <div className="app">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Bot size={19}/></div><span>Personal AI</span></div>
      <nav className="nav">{nav.map(([label, Icon]) => <button key={label} className={page === label ? "active" : ""} onClick={() => setPage(label)}><Icon size={18}/><span>{label}</span></button>)}</nav>
    </aside>
    <main className="main">
      <header className="topbar"><strong>{page}</strong><div className="muted">Owner workspace</div></header>
      <div className="content">
        {page === "Dashboard" && <Dashboard onNavigate={setPage} />}
        {page === "AI Chat" && <Chat />}
        {page === "Voice Assistant" && <Voice />}
        {page === "My Profile" && <ProfilePage />}
        {page === "Knowledge Base" && <KnowledgePage onNavigate={setPage} />}
        {page === "Documents" && <DocumentsPage />}
        {page === "Long-Term Memory" && <MemoryPage />}
        {page === "Conversation History" && <HistoryPage />}
        {page === "Settings" && <SettingsPage />}
      </div>
    </main>
    <nav className="mobile-nav" aria-label="Main navigation">
      {mobileNav.map(([destination,label,Icon])=><button
        key={destination}
        className={page===destination?"active":""}
        aria-current={page===destination?"page":undefined}
        onClick={()=>setPage(destination)}
      ><Icon size={19}/><span>{label}</span></button>)}
    </nav>
  </div>;
}

function Dashboard({onNavigate}:{onNavigate:(page:Page)=>void}) {
  const [stats, setStats] = useState({ knowledge_records: 0, documents: 0, memories: 0, conversations: 0 });
  useEffect(() => { api<typeof stats>("/dashboard/stats").then(setStats).catch(() => undefined); }, []);
  return <>
    <h1 className="title">Good day</h1><p className="subtitle">Your personal knowledge workspace</p>
    <div className="grid">
      <div className="card"><span className="muted">Knowledge records</span><div className="stat">{stats.knowledge_records}</div></div>
      <div className="card"><span className="muted">Documents</span><div className="stat">{stats.documents}</div></div>
      <div className="card"><span className="muted">Long-term memories</span><div className="stat">{stats.memories}</div></div>
      <div className="card"><span className="muted">Conversations</span><div className="stat">{stats.conversations}</div></div>
    </div>
    <h2 className="section-title">Quick access</h2>
    <div className="grid quick-access">
      <button className="card quick-link" onClick={()=>onNavigate("Documents")}><FileText size={19}/>Upload a document</button>
      <button className="card quick-link" onClick={()=>onNavigate("My Profile")}><UserRound size={19}/>Edit my profile</button>
      <button className="card quick-link" onClick={()=>onNavigate("Conversation History")}><History size={19}/>Conversation history</button>
      <button className="card quick-link" onClick={()=>onNavigate("Settings")}><Settings size={19}/>Assistant settings</button>
    </div>
  </>;
}

function Chat() {
  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState<number>();
  const [messages, setMessages] = useState<{role:string;text:string}[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function send() {
    if (!message.trim() || busy) return;
    const text = message.trim(); setMessage(""); setBusy(true); setError("");
    setMessages(v => [...v, { role:"user", text }]);
    try {
      const result = await api<{conversation_id:number;response:string}>("/chat", { method:"POST", body:JSON.stringify({ message:text, conversation_id:conversationId }) });
      setConversationId(result.conversation_id);
      setMessages(v => [...v, { role:"assistant", text:result.response }]);
    } catch (e) { setError(e instanceof Error ? e.message : "Chat request failed"); }
    finally { setBusy(false); }
  }
  return <div className="chat">
    <div className="messages">{messages.map((m,i)=><div key={i} className={`bubble ${m.role === "user" ? "user" : ""}`}>{m.text}</div>)}</div>
    {error && <div className="error">{error}</div>}
    <div className="composer"><input value={message} onChange={e=>setMessage(e.target.value)} onKeyDown={e=>e.key==="Enter" && send()} placeholder="Ask about your profile, work, or knowledge..." /><button className="btn" onClick={send} disabled={busy}><Send size={17}/>{busy?"Thinking...":"Send"}</button></div>
  </div>;
}

function ProfilePage() {
  const [profile, setProfile] = useState<Record<string,string>>({});
  const [saved, setSaved] = useState(false);
  useEffect(() => { api<Record<string,string>>("/profile").then(setProfile).catch(()=>undefined); }, []);
  const fields = ["full_name","preferred_name","location","introduction","professional_title","organization","professional_summary","work_experience","skills","education","certifications","communication_preferences","preferred_language","additional_notes"];
  async function save() { await api("/profile",{method:"PUT",body:JSON.stringify(profile)}); setSaved(true); setTimeout(()=>setSaved(false),2000); }
  return <><h1 className="title">My Profile</h1><p className="subtitle">The facts your assistant uses to represent you</p>
    <div className="grid">{fields.map(field => <div className="field" key={field}><label>{field.replace(/_/g," ")}</label>{field.includes("summary")||field.includes("experience")||field.includes("notes")||field==="introduction"||field==="additional_notes" ? <textarea rows={4} value={profile[field]||""} onChange={e=>setProfile(v=>({...v,[field]:e.target.value}))}/> : <input value={profile[field]||""} onChange={e=>setProfile(v=>({...v,[field]:e.target.value}))}/>}</div>)}</div>
    <div className="row" style={{marginTop:16}}><button className="btn" onClick={save}>Save profile</button>{saved&&<span className="success">Saved</span>}</div>
  </>;
}

function KnowledgePage({onNavigate}:{onNavigate:(page:Page)=>void}) {
  const [items,setItems]=useState<Knowledge[]>([]);
  const [form,setForm]=useState({category:"Preferences",title:"",content:"",source:"",confidence:1});
  const load=()=>api<Knowledge[]>("/knowledge").then(setItems).catch(()=>setItems([]));
  useEffect(() => { void load(); },[]);
  async function add(){if(!form.title.trim()||!form.content.trim())return;await api("/knowledge",{method:"POST",body:JSON.stringify(form)});setForm({...form,title:"",content:""});load();}
  async function remove(id:number){await api(`/knowledge/${id}`,{method:"DELETE"});load();}
  return <><div className="page-heading"><div><h1 className="title">Knowledge Base</h1><p className="subtitle">Structured personal facts and provenance</p></div><button className="btn secondary" onClick={()=>onNavigate("Documents")}><FileText size={16}/>Documents</button></div>
    <div className="card stack"><div className="grid"><input placeholder="Title" value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/><select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{["Personal Profile","Professional Background","Technical Skills","Work Experience","Projects","Education","Certifications","Daily Routine","Relationships and Contacts","Preferences","Goals and Plans","Important Events","Other Personal Information"].map(v=><option key={v}>{v}</option>)}</select><input placeholder="Source" value={form.source} onChange={e=>setForm({...form,source:e.target.value})}/></div><textarea placeholder="Knowledge content" rows={4} value={form.content} onChange={e=>setForm({...form,content:e.target.value})}/><button className="btn" onClick={add}>Add knowledge</button></div>
    <div className="stack" style={{marginTop:16}}>{items.map(item=><div className="card row" key={item.id} style={{justifyContent:"space-between"}}><div><strong>{item.title}</strong><div className="muted">{item.category} - {item.content}</div></div><button className="btn danger" onClick={()=>remove(item.id)}><Trash2 size={16}/></button></div>)}</div>
  </>;
}

function DocumentsPage() {
  const [items,setItems]=useState<Document[]>([]);
  const [error,setError]=useState("");
  const load=()=>api<Document[]>("/documents").then(setItems).catch(e=>setError(e.message));
  useEffect(() => { void load(); },[]);
  async function upload(file?:File){if(!file)return;setError("");const data=new FormData();data.append("file",file);const response=await fetch("/api/v1/documents/upload",{method:"POST",body:data});if(!response.ok){const body=await response.json().catch(()=>({detail:"Upload failed"}));setError(body.detail);return;}load();}
  async function remove(id:number){await api(`/documents/${id}`,{method:"DELETE"});load();}
  return <><h1 className="title">Documents</h1><p className="subtitle">PDF, Word, text, spreadsheet, and presentation knowledge</p>
    <div className="card row"><input type="file" onChange={e=>upload(e.target.files?.[0])}/><Upload size={18}/></div>{error&&<p className="error">{error}</p>}
    <div className="stack" style={{marginTop:16}}>{items.map(item=><div className="card row" key={item.id} style={{justifyContent:"space-between"}}><div><strong>{item.filename}</strong><div className={item.status==="failed"?"error":"muted"}>{item.status}{item.error?` - ${item.error}`:""}</div></div><button className="btn danger" onClick={()=>remove(item.id)}><Trash2 size={16}/></button></div>)}</div>
  </>;
}

function MemoryPage() {
  const [items,setItems]=useState<Memory[]>([]);
  const [content,setContent]=useState("");
  const load=()=>api<Memory[]>("/memories").then(setItems).catch(()=>setItems([]));
  useEffect(() => { void load(); },[]);
  async function add(){if(!content.trim())return;await api("/memories",{method:"POST",body:JSON.stringify({category:"Other",content,confirmed:true,permanent:true,importance:5})});setContent("");load();}
  async function remove(id:number){await api(`/memories/${id}`,{method:"DELETE"});load();}
  return <><h1 className="title">Journal & Memory</h1><p className="subtitle">Review, correct, or remove information saved by voice and manual entry</p>
    <div className="card row"><input placeholder="Add a confirmed memory..." value={content} onChange={e=>setContent(e.target.value)}/><button className="btn" onClick={add}>Save</button></div>
    <div className="stack" style={{marginTop:16}}>{items.map(item=><div className="card row" key={item.id} style={{justifyContent:"space-between"}}><div><strong>{item.category}</strong><div className="muted">{item.content}</div><small className="muted">{new Date(item.created_at).toLocaleString()}{item.source?` · ${item.source}`:""}</small></div><button className="btn danger" onClick={()=>remove(item.id)}><Trash2 size={16}/></button></div>)}</div>
  </>;
}

function HistoryPage() {
  const [items,setItems]=useState<Conversation[]>([]);
  useEffect(()=>{api<Conversation[]>("/conversations").then(setItems).catch(()=>setItems([]));},[]);
  return <><h1 className="title">Conversation History</h1><p className="subtitle">Saved text and voice sessions</p>
    <div className="stack">{items.map(item=><div className="card" key={item.id}><strong>{item.title}</strong><div className="muted">{new Date(item.updated_at).toLocaleString()}</div></div>)}</div>
  </>;
}

function SettingsPage() {
  const [settings,setSettings]=useState({system_prompt:"",text_model:"",live_model:""});
  const [saved,setSaved]=useState(false);
  useEffect(()=>{api<typeof settings>("/settings").then(setSettings).catch(()=>undefined);},[]);
  async function save(){await api("/settings",{method:"PUT",body:JSON.stringify(settings)});setSaved(true);}
  return <><h1 className="title">Settings</h1><p className="subtitle">Configure models and assistant behavior</p>
    <div className="stack card"><div className="field"><label>System prompt</label><textarea rows={8} value={settings.system_prompt} onChange={e=>setSettings({...settings,system_prompt:e.target.value})}/></div><div className="grid"><div className="field"><label>Text model</label><input value={settings.text_model} onChange={e=>setSettings({...settings,text_model:e.target.value})}/></div><div className="field"><label>Live model</label><input value={settings.live_model} onChange={e=>setSettings({...settings,live_model:e.target.value})}/></div></div><button className="btn" onClick={save}>Save settings</button>{saved&&<span className="success">Saved</span>}</div>
  </>;
}

function Voice() {
  type VoiceMode = "personal" | "daily_update" | "visitor";
  type VoiceStatus = "Ready" | "Connecting" | "Listening" | "Thinking" | "Speaking" | "Microphone muted" | "Stopped" | "Disconnected" | "Connection error";
  const [status,setStatus]=useState<VoiceStatus>("Ready");
  const [mode,setMode]=useState<VoiceMode>("personal");
  const [muted,setMuted]=useState(false);
  const [transcript,setTranscript]=useState("");
  const [memoryNotice,setMemoryNotice]=useState("");
  const socketRef=useRef<WebSocket|null>(null);
  const streamRef=useRef<MediaStream|null>(null);
  const workletRef=useRef<AudioWorkletNode|null>(null);
  const sourceRef=useRef<MediaStreamAudioSourceNode|null>(null);
  const muteGainRef=useRef<GainNode|null>(null);
  const contextRef=useRef<AudioContext|null>(null);
  const playbackRef=useRef<AudioContext|null>(null);
  const nextPlaybackTimeRef=useRef(0);
  const mutedRef=useRef(false);
  const stoppingRef=useRef(false);
  const statusRef=useRef<VoiceStatus>("Ready");
  const transcriptEndRef=useRef<HTMLDivElement|null>(null);
  const sessionGenerationRef=useRef(0);
  const transcriptTextRef=useRef("");
  const lastSpeakerRef=useRef<"You"|"Assistant"|null>(null);
  const lastSpeakerTextRef=useRef("");

  function updateStatus(next: VoiceStatus) {
    statusRef.current=next;
    setStatus(next);
  }

  function cleanup() {
    socketRef.current?.close();
    socketRef.current=null;
    streamRef.current?.getTracks().forEach(track=>track.stop());
    streamRef.current=null;
    sourceRef.current?.disconnect();
    sourceRef.current=null;
    workletRef.current?.disconnect();
    workletRef.current=null;
    muteGainRef.current?.disconnect();
    muteGainRef.current=null;
    void contextRef.current?.close();
    contextRef.current=null;
    void playbackRef.current?.close();
    playbackRef.current=null;
    nextPlaybackTimeRef.current=0;
  }

  function stop() {
    sessionGenerationRef.current+=1;
    stoppingRef.current=true;
    mutedRef.current=false;
    setMuted(false);
    cleanup();
    updateStatus("Stopped");
  }

  function failVoice(message: string) {
    appendTranscript("Assistant",message);
    stoppingRef.current=true;
    cleanup();
    updateStatus("Connection error");
  }

  function appendTranscript(speaker: "You" | "Assistant", text: string) {
    if (!text.trim()) return;
    const sameSpeaker=lastSpeakerRef.current===speaker;
    const previous=sameSpeaker?lastSpeakerTextRef.current:"";
    const merged=mergeSpeechText(previous,text);
    const addition=previous?merged.slice(previous.length).trim():merged;
    if(previous&&!addition) return;
    const prefix=sameSpeaker?" ":`${transcriptTextRef.current?"\n":""}${speaker}: `;
    transcriptTextRef.current+=prefix+addition;
    lastSpeakerRef.current=speaker;
    lastSpeakerTextRef.current=merged;
    setTranscript(transcriptTextRef.current);
  }

  async function playAudio(data: ArrayBuffer | Blob) {
    const audio=playbackRef.current;
    if (!audio || audio.state === "closed") return;
    const bytes=data instanceof Blob ? await data.arrayBuffer() : data;
    if (bytes.byteLength === 0) return;
    const samples=new Int16Array(bytes);
    const buffer=audio.createBuffer(1,samples.length,24000);
    const channel=buffer.getChannelData(0);
    for(let i=0;i<samples.length;i++) channel[i]=samples[i]/32768;
    const source=audio.createBufferSource();
    source.buffer=buffer;
    source.connect(audio.destination);
    const startAt=Math.max(audio.currentTime,nextPlaybackTimeRef.current);
    source.start(startAt);
    nextPlaybackTimeRef.current=startAt+buffer.duration;
  }

  function setMicrophoneMuted(nextMuted: boolean) {
    mutedRef.current=nextMuted;
    streamRef.current?.getAudioTracks().forEach(track=>{track.enabled=!nextMuted;});
    setMuted(nextMuted);
    if (statusRef.current==="Listening" || statusRef.current==="Microphone muted") {
      updateStatus(nextMuted ? "Microphone muted" : "Listening");
    }
  }

  async function start() {
    if (statusRef.current==="Connecting" || statusRef.current==="Listening" || statusRef.current==="Speaking" || statusRef.current==="Thinking" || statusRef.current==="Microphone muted") return;
    const sessionGeneration=++sessionGenerationRef.current;
    stoppingRef.current=false;
    mutedRef.current=false;
    setMuted(false);
    transcriptTextRef.current="";
    lastSpeakerRef.current=null;
    lastSpeakerTextRef.current="";
    setTranscript("");
    setMemoryNotice("");
    updateStatus("Connecting");
    try {
      const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
      if (sessionGeneration!==sessionGenerationRef.current) {
        stream.getTracks().forEach(track=>track.stop());
        return;
      }
      streamRef.current=stream;
      const context=new AudioContext({sampleRate:16000});
      contextRef.current=context;
      await context.resume();
      if (context.sampleRate!==16000) throw new Error(`Your browser audio is ${context.sampleRate} Hz; 16 kHz microphone capture is required.`);
      const playback=new AudioContext();
      playbackRef.current=playback;
      await playback.resume();
      await context.audioWorklet.addModule(URL.createObjectURL(new Blob([`
        class PCMProcessor extends AudioWorkletProcessor {
          constructor() {
            super();
            this.buffer = [];
          }
          process(inputs) {
            const input=inputs[0]?.[0];
            if (input) {
              const pcm=new Int16Array(input.length);
              for(let i=0;i<input.length;i++) pcm[i]=Math.max(-1,Math.min(1,input[i]))*32767;
              this.buffer.push(pcm);
              if (this.buffer.length >= 10) {
                const length=this.buffer.reduce((total, chunk)=>total+chunk.length,0);
                const combined=new Int16Array(length);
                let offset=0;
                for (const chunk of this.buffer) {
                  combined.set(chunk,offset);
                  offset+=chunk.length;
                }
                this.buffer=[];
                this.port.postMessage(combined.buffer,[combined.buffer]);
              }
            }
            return true;
          }
        }
        registerProcessor("pcm-processor", PCMProcessor);
      `],{type:"text/javascript"})));
      const socket=new WebSocket(`${location.protocol==="https:"?"wss":"ws"}://${location.host}/api/v1/voice/ws?mode=${mode}`);
      socketRef.current=socket;
      socket.binaryType="arraybuffer";
      socket.onmessage=event=>{
        if(typeof event.data==="string"){
          const payload=JSON.parse(event.data);
          if(payload.type==="ready"){
            updateStatus("Listening");
            const opening={
              personal:"In Nepali, briefly greet the owner and say you are ready to help with saved information and voice commands. Follow the owner's spoken language in later replies.",
              daily_update:"In Nepali, say you are ready to record today's update and explain briefly that what the owner says in this mode is saved to their Journal. Follow the owner's spoken language in later replies.",
              visitor:"Start in Nepali and speak naturally in first person as Biwas. Do not call anyone malik or introduce yourself as an AI assistant. For Biwas's personal information, use saved facts confidently; if one is missing, say 'यो कुरा चाहिँ सोचेर पछि भन्छु है।' Answer general questions from model knowledge. For small talk, say naturally: 'केही छैन, यसै बसिरहेको छु, तपाईं के गर्दै हुनुहुन्छ?' Then follow the visitor's language, preferring Nepali if unclear.",
            }[mode];
            socket.send(JSON.stringify({type:"text",text:opening}));
          }
          if(payload.type==="transcript"){
            appendTranscript("Assistant",payload.text||"");
            updateStatus("Speaking");
          }
          if(payload.type==="input_transcript"){
            appendTranscript("You",payload.text||"");
            updateStatus("Thinking");
          }
          if(payload.type==="turn_complete") updateStatus(mutedRef.current?"Microphone muted":"Listening");
          if(payload.type==="memory_saved"){
            setMemoryNotice(payload.created
              ? `Saved to Journal under ${payload.category}.`
              : `This update is already saved under ${payload.category}.`);
          }
          if(payload.type==="error"){
            failVoice(payload.message||"Voice service error.");
          }
        } else {
          updateStatus("Speaking");
          void playAudio(event.data);
        }
      };
      const connected=await new Promise<void>((resolve,reject)=>{
        socket.onopen=()=>resolve();
        socket.onerror=()=>reject(new Error("Could not connect to the voice service."));
        socket.onclose=()=>reject(new Error("The voice service closed the connection."));
      });
      void connected;
      const source=context.createMediaStreamSource(stream);
      const node=new AudioWorkletNode(context,"pcm-processor");
      const silentGain=context.createGain();
      silentGain.gain.value=0;
      sourceRef.current=source;
      workletRef.current=node;
      muteGainRef.current=silentGain;
      source.connect(node);
      node.connect(silentGain);
      silentGain.connect(context.destination);
      node.port.onmessage=(event)=>{
        if (!mutedRef.current && socket.readyState===WebSocket.OPEN) {
          socket.send(event.data);
        }
      };
      socket.onclose=()=>{
        if (!stoppingRef.current) {
          stoppingRef.current=true;
          cleanup();
          updateStatus("Disconnected");
        }
      };
      socket.onerror=()=>{
        if (!stoppingRef.current) {
          stoppingRef.current=true;
          cleanup();
          updateStatus("Connection error");
        }
      };
    } catch(error) {
      if (sessionGeneration!==sessionGenerationRef.current) return;
      stoppingRef.current=true;
      cleanup();
      updateStatus("Connection error");
      appendTranscript("Assistant",error instanceof Error?error.message:"Microphone unavailable.");
    }
  }

  useEffect(()=>{
    transcriptEndRef.current?.scrollIntoView({behavior:"smooth"});
  },[transcript]);

  useEffect(()=>()=> {
    sessionGenerationRef.current+=1;
    stoppingRef.current=true;
    cleanup();
  },[]);

  const active=["Connecting","Listening","Thinking","Speaking","Microphone muted"].includes(status);
  const orbActive=["Listening","Thinking","Speaking"].includes(status);
  const modeDescriptions: Record<VoiceMode,string>={
    personal:"Ask questions using saved information. Say “remember…” to add a personal note.",
    daily_update:"Tell me what you did, what you are planning, or what you are into. Each completed turn is saved to Journal.",
    visitor:"Let visitors talk with me as Biwas. I answer Biwas-specific questions from saved information, general questions from model knowledge, and say I will get back to them when personal information is missing. Visitor speech is not saved.",
  };

  return <section className="voice-page">
    <h1 className="title">Voice Assistant</h1>
    <p className="subtitle">Choose a mode before starting. Voice starts in Nepali and follows the speaker's language.</p>
    <div className="voice-panel card">
      <div className="voice-modes" role="group" aria-label="Voice session mode">
        <button className={mode==="personal"?"active":""} disabled={active} onClick={()=>setMode("personal")}><UserRound size={17}/>My assistant</button>
        <button className={mode==="daily_update"?"active":""} disabled={active} onClick={()=>setMode("daily_update")}><Database size={17}/>Log my day</button>
        <button className={mode==="visitor"?"active":""} disabled={active} onClick={()=>setMode("visitor")}><MessageSquare size={17}/>Talk with someone</button>
      </div>
      <p className="mode-description">{modeDescriptions[mode]}</p>
      <div className="orb-wrap">
        <div className={`orb ${orbActive?"active":""} ${status==="Speaking"?"speaking":""} ${status==="Thinking"?"thinking":""} ${muted?"muted":""}`} aria-hidden="true" />
      </div>
      <div className="voice-status" role="status" aria-live="polite">
        <span className={`status-dot ${active?"online":""} ${status==="Connection error"?"failed":""}`} />
        <strong>{status}</strong>
      </div>
      <p className="voice-help">
        {status==="Ready"||status==="Stopped"||status==="Disconnected"||status==="Connection error"
          ? "Select Start conversation, allow microphone access, then speak."
          : status==="Connecting" ? "Connecting to Gemini Live..."
          : status==="Microphone muted" ? "Your microphone is paused. Unmute it when you are ready."
          : status==="Thinking" ? "I heard you. Preparing a reply..."
          : status==="Speaking" ? "The assistant is replying. You can interrupt by speaking."
          : "Listening. Speak whenever you are ready."}
      </p>
      <div className="voice-controls">
        {!active
          ? <button className="btn" onClick={start}><Mic size={17}/>Start conversation</button>
          : <button className="btn danger" onClick={stop}><PhoneOff size={17}/>End conversation</button>}
        <button className="btn secondary" onClick={()=>setMicrophoneMuted(!mutedRef.current)} disabled={!active || status==="Connecting"}>
          {muted?<Mic size={17}/>:<MicOff size={17}/>}
          {muted?"Unmute microphone":"Mute microphone"}
        </button>
      </div>
      <div className="transcript-card">
        <div className="transcript-heading"><strong>Conversation transcript</strong><span className="muted">{transcript ? "Live" : "Waiting for conversation"}</span></div>
        {memoryNotice&&<p className="memory-notice" role="status">{memoryNotice}</p>}
        <div className="transcript-text">{transcript||"Your words and the assistant’s replies will appear here."}<div ref={transcriptEndRef}/></div>
      </div>
    </div>
  </section>;
}
