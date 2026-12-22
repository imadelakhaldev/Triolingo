"""
streaming utilities used for Gemini realtime websocket proxy
"""


# standard imports
import asyncio
import json
import time
from typing import Any

# importing context manager utilities
from contextlib import asynccontextmanager

# pip install websockets
# interacting with gemini's realtime websocket service
import websockets

# importing firebase storage helper utils
from coglex.services.storage.utils import _insert

# importing config
import config as _config


# gemini configurations
GEMINI_MODEL = _config.GEMINI_MODEL
GEMINI_KEY   = _config.GEMINI_KEY

# optional conversation configurations
INIT  = "[ SYSTEM INSTRUCTION: CALL IS CONNECTED, GREET THE PARTICIPANT. ]"
RESUME = "[ SYSTEM INSTRUCTION: SESSION RESUMING AFTER A BRIEF RECONNECTION DUE TO CONTEXT WINDOW LIMIT. DO NOT RESTART OR GREET AGAIN. CONTINUE THE LESSON EXACTLY WHERE YOU LEFT OFF. ]"
TOOL  = "[ SYSTEM INSTRUCTION: THE SESSION IS NOW OVER. CALL submit_scores TOOL WITH HONEST CRITICAL SCORES REFLECTING THIS STUDENT'S ACTUAL PERFORMANCE THROUGHOUT THE LESSON. ]"
EXIT  = "[ SYSTEM INSTRUCTION: CALL IS ENDING, GOODBYE THE PARTICIPANT. ]"

# base configuration translated strictly to raw Gemini Live API JSON format
BASE_CONFIG = {
    "generationConfig": {
        "responseModalities": ["AUDIO"],
        "speechConfig": {
            "voiceConfig": {
                "prebuiltVoiceConfig": {"voiceName": "Kore"}
            }
        },
        "thinkingConfig": {
            # for gemini-3.1-flash-live-preview
            "thinkingLevel": "minimal", # minimal (no thoughts), low, medium, high
            "includeThoughts": True

            # For gemini-2.5-flash-native-audio-preview-12-2025
            # "thinkingBudget": 0, # -1 (automatic), 0 (no thoughts), 128, 512, 1024, 2048
            # "includeThoughts": True
        }
    },
    # dynamically injected by the calling route
    # "systemInstruction": {
    #     "parts": [{"text": "YOU ARE A HELPFUL VOICE ASSISTANT."}]
    # },
    "inputAudioTranscription": {},
    "outputAudioTranscription": {},
    "realtimeInputConfig": {
        "activityHandling": "START_OF_ACTIVITY_INTERRUPTS"
    },
    "contextWindowCompression": {
        "triggerTokens": 6144,
        "slidingWindow": {"targetTokens": 3072}
    },
    "tools": [{
        "functionDeclarations": [{
            "name": "submit_scores",
            "description": (
                "Submit strict, honest evaluation scores for the student based on their actual "
                "performance throughout the lesson."
            ),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "experience": {
                        "type": "INTEGER",
                        "description": (
                            "0-512, rate the student's learning experience in earning experience points."
                        )
                    },
                    "completion": {
                        "type": "INTEGER",
                        "description": (
                            "0-100%, rate the completion of the lesson in percentage."
                        )
                    }
                },
                "required": ["experience", "completion"]
            }
        }]
    }]
}


@asynccontextmanager
async def pure_gemini_connect(model: str, api_key: str, config: dict):
    """
    clean context manager for raw gemini web sockets to replace the gen ai sdk
    
    args:
        model (str): gemini model name
        api_key (str): gemini api key
        config (dict): gemini configuration

    yields:
        websockets.WebSocketClientProtocol: gemini websocket connection
    """
    # using raw gemini websocket endpoint and api key to connect
    async with websockets.connect(f"wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key={api_key}") as ws:
        # merge the model dynamically into the config and wrap in 'setup' frame
        # send mandatory initial setup frame
        await ws.send(json.dumps({
            "setup": {
                "model": f"models/{model}",
                **config
            }
        }))

        # yielding the raw socket perfectly prepped for streaming
        yield ws


# phase 1: main call session
async def phase_call(client: Any, system: str, init: str, uid: str, limit: float) -> str | None:
    """
    runs the main conversation loop for the duration of the call
    
    args:
        client: websocket client
        system: system prompt
        init: initial message
        uid: user id
        limit: time limit
    
    returns:
        gemini session handle
    """
    # global session handle for the main session
    GEMINI_HANDLE = None

    # continious loop until the call is terminated disconnections (from both sides) or timeout
    while True:
        # copying the same base configuration
        config = dict(BASE_CONFIG)

        # dynamically inject the system prompt
        config["systemInstruction"] = {"parts": [{"text": system}]}

        if GEMINI_HANDLE:
            # updating config with session resumption
            config["sessionResumption"] = {"handle": GEMINI_HANDLE}

        try:
            # establish a raw websocket connection with gemini's realtime service
            async with pure_gemini_connect(model=GEMINI_MODEL, api_key=GEMINI_KEY, config=config) as gemini:
                # this is no longer required since the websocket connection sends a setup frame immediately after connection to client through the loops below
                # # handle is unavailable, indicating first session
                # if GEMINI_HANDLE is None:
                #     # sending setup completion signal to client
                #     # CancelledError will bubble up here if client left
                #     await client.send(json.dumps(
                #         {"setupComplete": True}
                #     ))

                # initiating conversation with gemini on first session only
                if (init is not None) and (GEMINI_HANDLE is None):
                    try:
                        # sending initiation instructions to gemini
                        await gemini.send(json.dumps({
                            "realtimeInput": {
                                "text": init
                            }
                        }))
                    except websockets.exceptions.ConnectionClosed as ex:
                        print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                        try:
                            # propagate gemini error to client
                            await client.close(ex.code, ex.reason)
                        except Exception as close_ex:
                            print(f"DEBUG: {uid} Client close error: {close_ex}")
                            pass

                        # terminating function, deliberately with no handle
                        return None

                # resumption reminder on reconnection
                elif GEMINI_HANDLE is not None:
                    try:
                        # sending resumption instructions to gemini
                        await gemini.send(json.dumps({
                            "realtimeInput": {
                                "text": RESUME
                            }
                        }))
                    except websockets.exceptions.ConnectionClosed as ex:
                        print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                        try:
                            # propagate gemini error to client
                            await client.close(ex.code, ex.reason)
                        except Exception as close_ex:
                            print(f"DEBUG: {uid} Client close error: {close_ex}")
                            pass

                        # terminating function, deliberately with handle
                        return GEMINI_HANDLE


                # client to gemini loop (event paradigm)
                async def C2G():
                    try:
                        # continiously listening for client messages
                        while True:
                            # getting message from client
                            frame = await client.receive()

                            # sending message to gemini
                            await gemini.send(frame)
                    except asyncio.CancelledError:
                        # client dropped, re-raise to cancel everything
                        raise


                # gemini to client loop (matching event paradigm)
                async def G2C():
                    # making global session handle accessible in the scope
                    nonlocal GEMINI_HANDLE

                    try:
                        # continiously listening for gemini messages
                        while True:
                            # getting message from gemini
                            frame = await gemini.recv()

                            # raw messages are in bytes
                            if isinstance(frame, bytes):
                                # decode to utf-8
                                frame = frame.decode("utf-8")

                            # parsing frame's content
                            content = json.loads(frame)

                            # skipping setup messages if not first session
                            if GEMINI_HANDLE is not None and "setupComplete" in content:
                                continue

                            # sending message to client
                            # raises CancelledError if client drops mid-stream
                            await client.send(frame)

                            # checking for resumable session event
                            if event := content.get("sessionResumptionUpdate"):
                                # extract handle, if session is resumable
                                if event.get("resumable") and (handle := event.get("newHandle")):
                                    # updating session handle
                                    GEMINI_HANDLE = handle

                            # update balance if its a usage metadata frame
                            # update user credits based on usage event messages if available
                            um = content.get('usageMetadata', {})

                            if um:
                                input_text = sum(
                                    d.get("tokenCount", 0)
                                    for d in um.get("promptTokensDetails", [])
                                    if d.get("modality") == "TEXT"
                                )

                                input_audio = sum(
                                    d.get("tokenCount", 0)
                                    for d in um.get("promptTokensDetails", [])
                                    if d.get("modality") == "AUDIO"
                                )

                                output_audio = sum(
                                    d.get("tokenCount", 0)
                                    for d in um.get("responseTokensDetails", [])
                                    if d.get("modality") == "AUDIO"
                                )

                                # persist changes on firebase
                                _insert("Transactions", [{
                                    "client": uid,
                                    "cost": (input_text * 1 + input_audio * 4 + output_audio * 16) * -1,
                                }])

                            # checking for session termination
                            if "goAway" in content:
                                # terminate current loop
                                return

                    # catching pure websocket communication errors from gemini
                    except websockets.exceptions.ConnectionClosed as ex:
                        print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                        try:
                            # propagate gemini error to client
                            await client.close(ex.code, ex.reason)
                        except Exception as close_ex:
                            print(f"DEBUG: {uid} Client close error: {close_ex}")
                            pass


                # timout signal concurrent task
                async def T0():
                    # sleeping until timeout duration deadline
                    await asyncio.sleep(max(limit - time.monotonic(), 0))


                # concurrent tasks to monitor
                coroutines = [
                    asyncio.create_task(C2G()),
                    asyncio.create_task(G2C()),
                ]

                if limit:
                    # adding timeout task if limit is provided
                    coroutines.append(asyncio.create_task(T0()))

                try:
                    # waiting for the first task to complete
                    done, pending = await asyncio.wait(
                        # list of coroutine tasks to monitor
                        coroutines,

                        # terminating concurrent task execution at first completion
                        return_when=asyncio.FIRST_COMPLETED,
                    )

                    # cleanup pending tasks
                    for task in pending:
                        # cancelling the task
                        task.cancel()

                        try:
                            # waiting for the task to complete cancellation
                            await task
                        except asyncio.CancelledError:
                            pass
                        except Exception as ex:
                            print(f"DEBUG: {uid} Task error: {ex}")
                            pass

                    # raise exception if a finished task caught one
                    for task in done:
                        task.result()

                # catching asgi server's cancelation request
                except asyncio.CancelledError:
                    # master cleanup if the asgi server cancels the whole request
                    for task in coroutines:
                        # cancelling the task
                        task.cancel()

                    # re-raising the exception to propagate it up
                    raise

        # catching pure websocket connection errors instead of sdk api errors
        except websockets.exceptions.WebSocketException:
            return GEMINI_HANDLE

        # no point in continuing the loop if no valid session handle exists
        if not GEMINI_HANDLE:
            break

        # breaking loop if the time limit has been reached
        if limit and time.monotonic() >= limit:
            break

    # returning the final session handle
    return GEMINI_HANDLE


# phase 2: tool session
async def phase_tool(client: Any, system: str, handle: str, tool: str, uid: str, target: str, level: str, unit: str, lesson: str) -> None:
    """
    runs the tool submission loop after the main conversation
    
    args:
        client: websocket client
        system: system prompt
        handle: gemini session handle
        tool: tool to call
        uid: user id
        target: target collection
        level: level
        unit: unit
        lesson: lesson
    
    returns:
        None
    """
    # copying the same base configuration
    config = dict(BASE_CONFIG)

    # dynamically inject the system prompt
    config["systemInstruction"] = {"parts": [{"text": system}]}

    # updating config with session resumption
    config["sessionResumption"] = {"handle": handle}

    try:
        # establishing a fresh real-time websocket connection to gemini
        async with pure_gemini_connect(model=GEMINI_MODEL, api_key=GEMINI_KEY, config=config) as gemini:
            try:
                # signalling end of audio input
                await gemini.send(json.dumps({
                    "realtimeInput": {
                        "audioStreamEnd": True
                    }
                }))

                # sending tool-calling instructions to gemini
                await gemini.send(json.dumps({
                    "realtimeInput": {
                        "text": tool
                    }
                }))

            # catching pure websocket communication errors from gemini
            except websockets.exceptions.ConnectionClosed as ex:
                print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                try:
                    # propagate gemini error to client
                    await client.close(ex.code, ex.reason)
                except Exception as close_ex:
                    print(f"DEBUG: {uid} Client close error: {close_ex}")
                    pass

                # terminating function
                return

            try:
                # continiously listening for gemini's responses
                while True:
                    # receiving next frame
                    frame = await gemini.recv()

                    # raw frames are sent as bytes
                    if isinstance(frame, bytes):
                        # decode to utf-8
                        frame = frame.decode("utf-8")

                    # parsing frame content to json
                    content = json.loads(frame)

                    # update balance if its a usage metadata frame
                    # update user credits based on usage event messages if available
                    um = content.get('usageMetadata', {})

                    if um:
                        input_text = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("promptTokensDetails", [])
                            if d.get("modality") == "TEXT"
                        )

                        input_audio = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("promptTokensDetails", [])
                            if d.get("modality") == "AUDIO"
                        )

                        output_audio = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("responseTokensDetails", [])
                            if d.get("modality") == "AUDIO"
                        )

                        # persist changes on firebase
                        _insert("Transactions", [{
                            "client": uid,
                            "cost": (input_text * 1 + input_audio * 4 + output_audio * 16) * -1,
                        }])

                    # skipping frames that don't contain tool call
                    if "toolCall" not in content:
                        continue

                    # sending tool-call frame to client
                    await client.send(frame)

                    # sneakpeaking into the tool-call
                    if call := content["toolCall"]["functionCalls"][0]:
                        # # printing tool-call information
                        # print(f"tool={call['name']} args={call.get('args', {})}")

                        # save session in database
                        _insert("Sessions", [{
                            "client": uid,
                            "language": target,
                            "stage": level,
                            "unit": unit,
                            "class": lesson,
                            "experience": call.get("args", {}).get("experience", 0),
                            "completion": call.get("args", {}).get("completion", 0),
                        }])

                        # terminating function
                        return

            # catching pure websocket communication errors from gemini
            except websockets.exceptions.ConnectionClosed as ex:
                print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                try:
                    # propagate gemini error to client
                    await client.close(ex.code, ex.reason)
                except Exception as close_ex:
                    print(f"DEBUG: {uid} Client close error: {close_ex}")
                    pass

    # catching pure websocket connection errors from gemini
    except websockets.exceptions.WebSocketException as ex:
        print(f"DEBUG: {uid} Gemini websocket error: {ex}")
        try:
            # propagate gemini error to client
            await client.close(1011, str(ex))
        except Exception as close_ex:
            print(f"DEBUG: {uid} Client close error: {close_ex}")
            pass


# phase 3: exit session
async def phase_exit(client: Any, system: str, handle: str, exit: str, uid: str) -> None:
    """
    runs the exit conversation after the tool submission
    
    args:
        client: websocket client
        system: system prompt
        handle: gemini session handle
        exit: exit message
        uid: user id
    
    returns:
        None
    """
    # copying the same base configuration
    config = dict(BASE_CONFIG)

    # dynamically inject the system prompt
    config["systemInstruction"] = {"parts": [{"text": system}]}

    # updating config with session resumption
    config["sessionResumption"] = {"handle": handle}

    try:
        # establishing a fresh real-time websocket connection to gemini
        async with pure_gemini_connect(model=GEMINI_MODEL, api_key=GEMINI_KEY, config=config) as gemini:
            try:
                # signalling end of audio input
                await gemini.send(json.dumps({
                    "realtimeInput": {
                        "audioStreamEnd": True
                    }
                }))

                # send interrupted to client to make it clear buffer and be ready for after-tool final goodbye audio
                await client.send(json.dumps({
                    "serverContent": {
                        "interrupted": True
                    }
                }))

                # sending exit instructions to gemini
                await gemini.send(json.dumps({
                    "realtimeInput": {
                        "text": exit
                    }
                }))

            # catching pure websocket communication errors from gemini
            except websockets.exceptions.ConnectionClosed as ex:
                print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                try:
                    # propagate gemini error to client
                    await client.close(ex.code, ex.reason)
                except Exception as close_ex:
                    print(f"DEBUG: {uid} Client close error: {close_ex}")
                    pass

                # terminating function
                return

            try:
                # continiously listening for gemini's responses
                while True:
                    # receiving next frame
                    frame = await gemini.recv()

                    # raw frames are sent as bytes
                    if isinstance(frame, bytes):
                        # decode to utf-8
                        frame = frame.decode("utf-8")

                    # parsing frame's content to json
                    content = json.loads(frame)

                    # update balance if its a usage metadata frame
                    # update user credits based on usage event messages if available
                    um = content.get('usageMetadata', {})

                    if um:
                        input_text = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("promptTokensDetails", [])
                            if d.get("modality") == "TEXT"
                        )

                        input_audio = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("promptTokensDetails", [])
                            if d.get("modality") == "AUDIO"
                        )

                        output_audio = sum(
                            d.get("tokenCount", 0)
                            for d in um.get("responseTokensDetails", [])
                            if d.get("modality") == "AUDIO"
                        )

                        # persist changes on firebase
                        _insert("Transactions", [{
                            "client": uid,
                            "cost": (input_text * 1 + input_audio * 4 + output_audio * 16) * -1,
                        }])

                    # skipping frames that don't contain server content
                    if "serverContent" not in content:
                        continue

                    # sending frame to client
                    # raises CancelledError to relay() if client disconnected
                    await client.send(frame)

                    # if gemini has completed the turn
                    if "turnComplete" in content.get("serverContent", {}):
                        # terminating function
                        return

            # catching pure websocket communication errors from gemini
            except websockets.exceptions.ConnectionClosed as ex:
                print(f"DEBUG: {uid} Gemini closed: code={ex.code} reason={ex.reason}")
                try:
                    # propagate gemini error to client
                    await client.close(ex.code, ex.reason)
                except Exception as close_ex:
                    print(f"DEBUG: {uid} Client close error: {close_ex}")
                    pass

    # catching pure websocket connection errors from gemini
    except websockets.exceptions.WebSocketException as ex:
        print(f"DEBUG: {uid} Gemini websocket error: {ex}")
        try:
            # propagate gemini error to client
            await client.close(1011, str(ex))
        except Exception as close_ex:
            print(f"DEBUG: {uid} Client close error: {close_ex}")
            pass


# main relay function
async def relay(client: Any, system: str, uid: str, target: str, level: str, unit: str, lesson: str, limit: float = None):
    """
    runs the entire call session, coordinating the three phases
    
    args:
        client: websocket client
        system: system prompt
        uid: user id
        target: target collection
        level: level
        unit: unit
        lesson: lesson
        limit: time limit
    
    returns:
        None
    """
    # caluclate timeout deadline if limit is set
    limit = time.monotonic() + (limit * 60) if limit else None

    try:
        # initiate main conversation session, and gather session handle
        handle = await phase_call(client, system, INIT, uid, limit)

        # would it be a good idea to send "interrupted" signals just like Gemini does to client, but this time in between phases?
        # The "interrupted" signals are sent by Gemini to the client to indicate that Gemini has been interrupted by a user request, and that it should stop what it is doing and start a new turn.
        # Sending interrupted signals in between phases would allow us to interrupt gemini, and start a new phase, if needed.

        # handle is None, an error occured before conversation started
        if not handle:
            # terminate the relay
            return

        # if tool calling instructions are provided
        if TOOL is not None:
            # initiate a tool calling session
            await phase_tool(client, system, handle, TOOL, uid, target, level, unit, lesson)

        # if exit instructions are provided
        if EXIT is not None:
            # initiate an exit session
            await phase_exit(client, system, handle, EXIT, uid)

    # catch any cancellation error (quart's client websocket diconnection)
    except asyncio.CancelledError as ex:
        print(f"DEBUG: {uid} Cancelled by client: {ex}")
        # re-raise so quart can cleanly tear down the route
        # we are using the "unnecessary" try-except block for later debugging and proper error handling
        raise
    finally:
        # always close the client connection cleanly when relay is done
        try:
            await client.close(1000)
        except Exception as ex:
            print(f"DEBUG: {uid} Client close error: {ex}")
            pass

    # if everything went well, at this point the relay is terminated normally
