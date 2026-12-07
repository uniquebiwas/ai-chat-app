import asyncio
import base64
import json
from fastapi import WebSocket
from google import genai
from google.genai import types
from app.core.config import settings
from app.services.voice_knowledge_service import VoiceKnowledgeService
from app.services.voice_memory_service import (
    explicit_memory_command,
    merge_transcription,
    nepal_today,
    save_voice_memory,
)

class GeminiLiveSession:
    def __init__(self, websocket: WebSocket, mode: str = "personal"):
        self.websocket = websocket
        self.mode = mode
        self.client = genai.Client(api_key=settings.google_api_key) if settings.google_api_key else None

    async def run(self):
        if self.client is None:
            await self.websocket.send_text(json.dumps({"type": "error", "message": "GOOGLE_API_KEY is not configured"}))
            return
        if not hasattr(self.client.aio, "live"):
            await self.websocket.send_text(json.dumps({"type": "error", "message": "Installed Google Gen AI SDK does not expose the Live API"}))
            return
        try:
            owner_name = await VoiceKnowledgeService().owner_name()
            owner_label = owner_name or "Biwas"
            mode_instructions = {
                "personal": (
                    "This is a private conversation with the owner. Save information only when the owner "
                    "explicitly says remember, save, note, or log it."
                ),
                "daily_update": (
                    "This is the owner's daily update session. Every completed user utterance is saved as "
                    "a dated memory. Acknowledge updates naturally; classify plans and interests accurately."
                ),
                "visitor": (
                    f"In this mode, speak as {owner_label} in first person. Be confident, warm, and casual; "
                    "never refer to him as 'the owner' or call anyone 'malik/malik ji'. Do not introduce "
                    "yourself as an AI assistant. If asked who you are, answer naturally as Biwas. Start "
                    "in conversational Nepali. After hearing the "
                    "visitor, match their language; use Nepali if it is unclear or mixed. For small talk like "
                    "'what are you doing?', respond naturally, for example: 'केही छैन, यसै बसिरहेको छु, "
                    "तपाईं के गर्दै हुनुहुन्छ?' For personal questions about Biwas, search saved information "
                    "and answer confidently in first person from a specific result that directly supports "
                    "the answer, without saying you searched or that the visitor told you. Unrelated saved "
                    "facts do not count as evidence. If no result directly supports a personal detail, do "
                    "not guess; reply exactly 'यो कुरा चाहिँ सोचेर पछि भन्छु है।' in Nepali, or translate "
                    "that exact meaning into the visitor's language. For general questions unrelated to "
                    "Biwas's personal life, answer normally using the model's general knowledge. Do not "
                    "save visitor speech."
                ),
            }
            search_tool = types.Tool(function_declarations=[
                types.FunctionDeclaration(
                    name="search_internal_information",
                    description=(
                        "Search saved profile, memories, structured knowledge, and uploaded documents for "
                        "facts about Biwas. Use for questions about Biwas's personal life, plans, or "
                        "preferences. Preserve words like today, yesterday, and tomorrow in the search "
                        "query so dated memories are matched correctly. Do not invent personal facts if no "
                        "result is found."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={"query": types.Schema(type="STRING")},
                        required=["query"],
                    ),
                    behavior="BLOCKING",
                )
            ])
            response_policy = (
                f"You are speaking as {owner_label}. For questions about {owner_label}'s personal "
                "facts, memories, plans, or preferences, call search_internal_information first. "
                "Use only a specific returned result that directly supports the personal answer; "
                "unrelated results do not count. Never invent personal details. If personal "
                "information is missing, use the exact requested 'tell you later' response. For "
                "unrelated general questions, answer from general model knowledge and be honest if uncertain. "
                "Keep replies to one or two short sentences, no more than 35 words. "
                if self.mode == "visitor"
                else (
                    "You are a voice assistant that may answer only from the owner's saved internal "
                    "information. For factual or personal questions, call search_internal_information "
                    "first. Never invent details or use general world knowledge as a substitute. If the "
                    "search has no answer, say that the information is not saved. Keep replies to one "
                    "or two short sentences, no more than 35 words. "
                )
            )
            language_policy = (
                "Detect the language the user speaks and reply in that language, including when "
                "switching languages. Translate retrieved information naturally instead of switching "
                "to the document's language. If no language can be inferred yet or it is unclear, "
                "prefer natural conversational Nepali. "
                + mode_instructions[self.mode]
            )
            date_policy = (
                f"Current local date in Asia/Kathmandu is {nepal_today().isoformat()}. "
                "Interpret today, yesterday, and tomorrow using this date. For relative-date "
                "questions, preserve the date phrase in the search query and never use a memory from a "
                "different local date."
            )
            config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],
                input_audio_transcription=types.AudioTranscriptionConfig(),
                output_audio_transcription=types.AudioTranscriptionConfig(),
                system_instruction=response_policy + language_policy + date_policy,
                tools=[search_tool],
            )
            async with self.client.aio.live.connect(model=settings.gemini_live_model, config=config) as session:
                await self.websocket.send_text(json.dumps({"type": "ready"}))
                pending_user_transcript = ""

                async def receive_browser_audio():
                    while True:
                        message = await self.websocket.receive()
                        if message["type"] == "websocket.disconnect":
                            return
                        if "text" in message:
                            payload = json.loads(message["text"])
                            if payload.get("type") == "text" and payload.get("text"):
                                await session.send_realtime_input(text=payload["text"])
                            if payload.get("type") == "audio" and payload.get("data"):
                                await session.send_realtime_input(
                                    audio=types.Blob(
                                        data=base64.b64decode(payload["data"]),
                                        mime_type="audio/pcm;rate=16000",
                                    )
                                )
                        if "bytes" in message:
                            await session.send_realtime_input(
                                audio=types.Blob(
                                    data=message["bytes"],
                                    mime_type="audio/pcm;rate=16000",
                                )
                            )

                async def receive_gemini_audio():
                    nonlocal pending_user_transcript
                    while True:
                        async for response in session.receive():
                            tool_call = getattr(response, "tool_call", None)
                            if tool_call:
                                function_responses = []
                                for call in getattr(tool_call, "function_calls", []) or []:
                                    if call.name == "search_internal_information":
                                        query = str((call.args or {}).get("query", "")).strip()
                                        information = (
                                            await VoiceKnowledgeService().search(query)
                                            if query
                                            else "No search query was provided."
                                        )
                                        function_responses.append(types.FunctionResponse(
                                            id=call.id,
                                            name=call.name,
                                            response={"information": information},
                                        ))
                                if function_responses:
                                    await session.send_tool_response(function_responses=function_responses)
                            server_content = getattr(response, "server_content", None)
                            if not server_content:
                                continue
                            input_transcription = getattr(server_content, "input_transcription", None)
                            if input_transcription and getattr(input_transcription, "text", None):
                                transcript_segment = input_transcription.text
                                pending_user_transcript = merge_transcription(
                                    pending_user_transcript,
                                    transcript_segment,
                                )
                                await self.websocket.send_text(json.dumps({
                                    "type": "input_transcript",
                                    "text": transcript_segment,
                                }))
                            output_transcription = getattr(server_content, "output_transcription", None)
                            if output_transcription and getattr(output_transcription, "text", None):
                                await self.websocket.send_text(json.dumps({"type": "transcript", "text": output_transcription.text}))
                            model_turn = getattr(server_content, "model_turn", None)
                            if model_turn:
                                for part in getattr(model_turn, "parts", []) or []:
                                    inline_data = getattr(part, "inline_data", None)
                                    if inline_data and getattr(inline_data, "data", None):
                                        await self.websocket.send_bytes(inline_data.data)
                            if getattr(server_content, "turn_complete", False):
                                memory_content = None
                                memory_mode = self.mode
                                if self.mode == "daily_update":
                                    memory_content = pending_user_transcript.strip()
                                elif self.mode == "personal":
                                    memory_content = explicit_memory_command(pending_user_transcript)
                                    memory_mode = "personal"
                                if memory_content:
                                    memory, created = await save_voice_memory(memory_content, memory_mode)
                                    await self.websocket.send_text(json.dumps({
                                        "type": "memory_saved",
                                        "category": memory.category,
                                        "created": created,
                                    }))
                                pending_user_transcript = ""
                                await self.websocket.send_text(json.dumps({"type": "turn_complete"}))

                browser_task = asyncio.create_task(receive_browser_audio())
                gemini_task = asyncio.create_task(receive_gemini_audio())
                done, pending = await asyncio.wait(
                    {browser_task, gemini_task},
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
                for task in done:
                    if not task.cancelled() and task.exception():
                        raise task.exception()
        except Exception as exc:
            await self.websocket.send_text(json.dumps({"type": "error", "message": f"Gemini Live unavailable: {exc}"}))
