import { useEffect, useRef, useState } from "react";
import { Bot, Brain, FileText, History, LayoutDashboard, Mic, Settings, UserRound, MessageSquare, Database, Square, Upload, Trash2, Send, Volume2 } from "lucide-react";
import { api } from "./services/api";
import type { Conversation, Document, Knowledge, Memory } from "./types";

type Page = "Dashboard" | "AI Chat" | "Voice Assistant" | "My Profile" | "Knowledge Base" | "Documents" | "Long-Term Memory" | "Conversation History" | "Settings";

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
        {page === "Dashboard" && <Dashboard />}
        {page === "AI Chat" && <Chat />}
        {page === "Voice Assistant" && <Voice />}
        {page === "My Profile" && <ProfilePage />}
        {page === "Knowledge Base" && <KnowledgePage />}
        {page === "Documents" && <DocumentsPage />}
        {page === "Long-Term Memory" && <MemoryPage />}
        {page === "Conversation History" && <HistoryPage />}
        {page === "Settings" && <SettingsPage />}
      </div>
    </main>
  </div>;
}

function Dashboard() {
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

function KnowledgePage() {
  const [items,setItems]=useState<Knowledge[]>([]);
  const [form,setForm]=useState({category:"Preferences",title:"",content:"",source:"",confidence:1});
  const load=()=>api<Knowledge[]>("/knowledge").then(setItems).catch(()=>setItems([]));
  useEffect(() => { void load(); },[]);
  async function add(){if(!form.title.trim()||!form.content.trim())return;await api("/knowledge",{method:"POST",body:JSON.stringify(form)});setForm({...form,title:"",content:""});load();}
  async function remove(id:number){await api(`/knowledge/${id}`,{method:"DELETE"});load();}
  return <><h1 className="title">Knowledge Base</h1><p className="subtitle">Structured personal facts and provenance</p>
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
  return <><h1 className="title">Long-Term Memory</h1><p className="subtitle">Review and correct what the assistant remembers</p>
    <div className="card row"><input placeholder="Add a confirmed memory..." value={content} onChange={e=>setContent(e.target.value)}/><button className="btn" onClick={add}>Save</button></div>
    <div className="stack" style={{marginTop:16}}>{items.map(item=><div className="card row" key={item.id} style={{justifyContent:"space-between"}}><div><strong>{item.category}</strong><div className="muted">{item.content}</div></div><button className="btn danger" onClick={()=>remove(item.id)}><Trash2 size={16}/></button></div>)}</div>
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
  const [status,setStatus]=useState("Ready");
  const [muted,setMuted]=useState(false);
  const [transcript,setTranscript]=useState("");
  const socketRef=useRef<WebSocket|null>(null);
  const streamRef=useRef<MediaStream|null>(null);
  const workletRef=useRef<AudioWorkletNode|null>(null);
  const contextRef=useRef<AudioContext|null>(null);

  function stop() {
    socketRef.current?.close();
    streamRef.current?.getTracks().forEach(track=>track.stop());
    workletRef.current?.disconnect();
    contextRef.current?.close();
    setStatus("Stopped");
  }

  async function start() {
    setStatus("Connecting");
    setTranscript("");
    try {
      const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
      streamRef.current=stream;
      const context=new AudioContext({sampleRate:16000});
      contextRef.current=context;
      await context.audioWorklet.addModule(URL.createObjectURL(new Blob([`
        class PCMProcessor extends AudioWorkletProcessor {
          process(inputs) {
            const input=inputs[0]?.[0];
            if (input) {
              const pcm=new Int16Array(input.length);
              for(let i=0;i<input.length;i++) pcm[i]=Math.max(-1,Math.min(1,input[i]))*32767;
              this.port.postMessage(pcm.buffer,[pcm.buffer]);
            }
            return true;
          }
        }
        registerProcessor("pcm-processor", PCMProcessor);
      `],{type:"text/javascript"})));
      const source=context.createMediaStreamSource(stream);
      const node=new AudioWorkletNode(context,"pcm-processor");
      workletRef.current=node;
      source.connect(node);
      node.port.onmessage=(event)=> {
        if (!muted && socketRef.current?.readyState===WebSocket.OPEN) {
          const bytes=new Uint8Array(event.data);
          let binary="";
          bytes.forEach(value=>binary+=String.fromCharCode(value));
          socketRef.current.send(JSON.stringify({type:"audio",data:btoa(binary)}));
        }
      };
      const protocol=location.protocol==="https:"?"wss":"ws";
      const socket=new WebSocket(`${protocol}://${location.host}/api/v1/voice/ws`);
      socketRef.current=socket;
      socket.onopen=()=>setStatus("Listening");
      socket.onmessage=async event=>{
        if(typeof event.data==="string"){
          const payload=JSON.parse(event.data);
          if(payload.type==="transcript") setTranscript(v=>v+(payload.text||""));
          if(payload.type==="error"){setStatus(payload.message);setTranscript(payload.message);}
        } else {
          setStatus("Speaking");
          const playback=new AudioContext({sampleRate:24000});
          const arrayBuffer=await event.data.arrayBuffer();
          const samples=new Int16Array(arrayBuffer);
          const buffer=playback.createBuffer(1,samples.length,24000);
          const channel=buffer.getChannelData(0);
          for(let i=0;i<samples.length;i++)channel[i]=samples[i]/32768;
          const sourceNode=playback.createBufferSource();sourceNode.buffer=buffer;sourceNode.connect(playback.destination);sourceNode.start();
          sourceNode.onended=()=>{playback.close();setStatus("Listening");};
        }
      };
      socket.onclose=()=>setStatus("Disconnected");
      socket.onerror=()=>setStatus("Connection error");
    } catch(error) {
      setStatus(error instanceof Error?error.message:"Microphone unavailable");
    }
  }

  useEffect(()=>()=>stop(),[]);
  return <><h1 className="title">Voice Assistant</h1><p className="subtitle">Real-time bidirectional Gemini voice conversation</p>
    <div className="orb-wrap"><div className={`orb ${status==="Listening"||status==="Speaking"?"active":""} ${muted?"muted":""}`} /></div>
    <div className="row" style={{justifyContent:"center"}}><button className="btn" onClick={start}><Mic size={17}/>Start conversation</button><button className="btn secondary" onClick={()=>setMuted(v=>!v)}><Volume2 size={17}/>{muted?"Unmute":"Mute"}</button><button className="btn danger" onClick={stop}><Square size={15}/>Stop</button></div>
    <div className="card" style={{margin:"20px auto 0",maxWidth:700,textAlign:"center"}}><strong>{status}</strong><div className="muted" style={{marginTop:8}}>{transcript||"Live transcription appears here"}</div></div>
  </>;
}
