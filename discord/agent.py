from google.adk.agents import Agent
from datetime import datetime
import time
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
import asyncio
from dotenv import load_dotenv
import webhook
from google.adk.planners import BuiltInPlanner, PlanReActPlanner
from google.adk.agents import LiveRequestQueue
from google.adk.agents.run_config import RunConfig
from google.adk.tools import google_search
import monitor_tools
from timer import CancellableTimer

load_dotenv()

APP_NAME = "weather_app"
USER_ID = "1234"
SESSION_ID = "session1234"


# Tried to InMemoryMemoryService but the token count just kept increasing whenever I called the agent to read it

        
class GoogleAgent:
    def __init__(self, name, channel_url = None,  tools = []):
        self.name = name
        self.tools = tools
        # self.tools.append(google_search)
        self.session_service = InMemorySessionService()
        with open(f"{name}_instructions.txt", "r") as f:
            instructions = f.read()
        self.channel_url = channel_url
        self.model = None
        asyncio.run(self.session_service.create_session(app_name="1_percent_app", user_id="user_123", session_id="session_123"))
    def construct_agent(self, model = None):
        intructions = ""
        with open(f"{self.name}_instructions.txt", "r") as f:
            instructions = f.read()
        if not model:
            model = self.model
        if "2.0" in model:
            root_agent = Agent(
                name=self.name,
                planner=PlanReActPlanner(),
                model=model,
                instruction=instructions,
                tools=self.tools,
            )
        else:
            root_agent = Agent(
                name=self.name,
                planner=BuiltInPlanner(
                    thinking_config=types.ThinkingConfig(
                        include_thoughts=False,
                        thinking_budget=2048,
                    ),
                ),
                model=model,
                instruction=instructions,
                tools=self.tools,
            )
        runner = Runner(agent=root_agent, app_name="1_percent_app", session_service=self.session_service)
        return runner

    async def reset_session(self):
        completed_session = await self.session_service.get_session(app_name="1_percent_app", user_id="user_123", session_id="session_123")
        print("Completed Session:", completed_session)
        new_session = await self.session_service.create_session(app_name="1_percent_app", user_id="user_123", session_id="session_123")
        end_of_session_events = completed_session.events[-5:]
        print("Last Event: ",end_of_session_events)
        for end_of_session_event in end_of_session_events:
            await self.session_service.append_event(new_session,end_of_session_event)
        # test = await self.session_service.get_session(app_name="1_percent_app", user_id="user_123", session_id="session_123")

    def model_rotation(self, iteration):
        next_iteration = iteration + 1
        if next_iteration > 4:
            next_iteration = 0
        if iteration == 0:
            return "gemini-2.5-pro", next_iteration
        elif iteration == 1:
            return "gemini-2.5-flash", next_iteration
        elif iteration == 2:
            return "gemini-2.5-flash-lite", next_iteration
        elif iteration == 3:
            return "gemini-2.0-flash", next_iteration
        elif iteration == 4:
            return "gemini-2.0-flash-lite", next_iteration
    async def monitor_call(self):
        iteration = 0
        while True:
            try:
                monitor_tools.get__desktop_screenshot()
                monitor_tools.get_phone_screenshot()
                time.sleep(5)
                with open("desktop_screenshot.png", "rb") as f:
                    desktop_bytes = f.read()
                with open("phone_screenshot.png", "rb") as f:
                    phone_bytes = f.read()
                break
            except Exception as e:
                print("Error getting screenshots:", e)
                time.sleep(60)
        while True:
            try:
                await self.session_service.create_session(app_name="1_percent_app", user_id="user_123", session_id="monitor_session")
                model, iteration = self.model_rotation(iteration)
                runner = self.construct_agent(model=model)
                content = types.Content(role="user", parts=[
                    types.Part(text="Here are two screenshots please analyze them and determine if the user is distracted or not. If they are distracted please use the tool isDistracted with True and the device they are using. If they are not distracted use the tool isDistracted with False and None for the device. Being Distracted means they are playing a video, watching entertainment youtube videos, shows, anime or reading manga. Messaging or text or communication doesn't count as being distracted in anyway\n Desktop Screenshot 1:"),
                    types.Part(inline_data=types.Blob(
                        mime_type="image/png",
                        data=desktop_bytes
                    )),
                    types.Part(text="\n Phone Screenshot 2:"),
                    types.Part(inline_data=types.Blob(
                        mime_type="image/png", 
                        data=phone_bytes
                    ))
                ])
        
                async for event in runner.run_async(user_id="user_123", session_id="monitor_session", new_message=content):
                        if event.is_final_response():
                            tk_count = event.usage_metadata.total_token_count
                            if (
                                event.content
                                and event.content.parts
                                and event.content.parts[0].text
                            ):
                                response = event.content.parts[0].text.strip()
                                print(f"==> Final Agent Response: {response}")
                            else:
                                print(
                                    "==> Final Agent Response: [No text content in final event]")
                await self.session_service.delete_session(app_name="1_percent_app", user_id="user_123", session_id="monitor_session")
                break
            except Exception as e:
                print(e)
                print("Retrying monitor call..., with iteration", iteration)
    async def github_commit_response(self,status,patch):
        iteration = 0
        while True:
            try:
                await self.session_service.create_session(app_name="1_percent_app", user_id="user_123", session_id="commit_session")
                model, iteration = self.model_rotation(iteration)
                runner = self.construct_agent(model=model)
                with open(f"github_instructions.txt", "r") as f:
                    instructions = f.read()
                content = types.Content(role="user", parts=[
                    types.Part(text=instructions),
                    types.Part(text="\n Here is the git status:\n"),
                    types.Part(text=status),
                    types.Part(text="\n Here is the git patch:\n"),
                    types.Part(text=patch)
                ])
        
                async for event in runner.run_async(user_id="user_123", session_id="commit_session", new_message=content):
                        if event.is_final_response():
                            tk_count = event.usage_metadata.total_token_count
                            if (
                                event.content
                                and event.content.parts
                                and event.content.parts[0].text
                            ):
                                response = event.content.parts[0].text.strip()
                                print(f"==> Final Agent Response: {response}")
                            else:
                                print(
                                    "==> Final Agent Response: [No text content in final event]")
                                    
                await self.session_service.delete_session(app_name="1_percent_app", user_id="user_123", session_id="commit_session")
                return response
                break
            except Exception as e:
                print(e)
                print("Retrying monitor call..., with iteration", iteration)
                
    async def call_agent(self, query, iteration = 0, role = "user",iterating = False, isolated = False):
        print(f"Calling agent with model iteration {iteration}")
        print(f"Query: {query}")
        try:
            if iteration == 0:
                self.model = "gemini-2.5-pro"
            elif iteration == 1:
                self.model = "gemini-2.5-flash"
            elif iteration == 2:
                self.model = "gemini-2.5-flash-lite"
            elif iteration == 3:
                self.model = "gemini-2.0-flash"
            elif iteration == 4:
                self.model = "gemini-2.0-flash-lite"
                iteration = -1
            runner = self.construct_agent()
            response = "No text in response"
            if iterating:
                temp_query = "Last model errored, Please continue your session for the prompt: " + query
                content = types.Content(role=role, parts=[types.Part(text=temp_query)])
            else:
                content = types.Content(role=role, parts=[types.Part(text=query)])
            session_id = "session_123"
            if isolated:
                await self.session_service.create_session(app_name="1_percent_app", user_id="user_123", session_id="isolated_session_123")
                session_id = "isolated_session_123"

          
            async for event in runner.run_async(user_id="user_123", session_id=session_id, new_message=content):
                if event.is_final_response():
                    tk_count = event.usage_metadata.total_token_count
                    if (
                        event.content
                        and event.content.parts
                        and event.content.parts[0].text
                    ):
                        response = event.content.parts[0].text.strip()
                        print(f"==> Final Agent Response: {response}")
                    else:
                        print(
                            "==> Final Agent Response: [No text content in final event]")

                    # print("\n🟢 TEXT FOUND\n", last_text, "\n")
            if isolated:
                await self.session_service.delete_session(app_name="1_percent_app", user_id="user_123", session_id="isolated_session_123")
            # After the loop, return the latest text content we saw
            if tk_count > 50000 and not isolated:
                print("Resetting session due to high token count...")
                await self.reset_session()
        
            while True:
                try:
                    print("Sending webhook message...")
                    max_len = 1000
                    chunks = [response[i:i+max_len] for i in range(0, len(response), max_len)]
                    
                    for idx, chunk in enumerate(chunks):
                        # First chunk → True, rest → False
                        webhook.send_webhook_message(self.channel_url, chunk, idx == 0)
                    
                    return response
                except Exception as e:
                    print(e)
                    if "503" in str(e):
                        print("Retrying webhook send in 10 seconds...")
                        time.sleep(10)
        except Exception as e:
            print(e)
            return await self.call_agent(query, iteration + 1, "model", True)






# def initalize_lock_in_agent(tools = []):
#     session_service = InMemorySessionService()
#     with open(f"lock_in_agent_instructions.txt", "r") as f:
#         instructions = f.read()
#     lock_in_agent = LlmAgent(
#         name="lock_in_agent",
#         model="gemini-live-2.5-flash-preview",
#         instruction=instructions,
#         tools=tools,
#     )
#     runner = Runner(
#     app_name="lock_in_app",
#     agent=lock_in_agent,
#     session_service=session_service
#     )
#     return runner


# async def start_agent_session(runner):
#     """Starts an agent session"""

#     # Create a Session
#     session = await runner.session_service.create_session(
#         app_name="lock_in_app",
#         user_id="user_123",  # Replace with actual user ID
#     )


#     run_config = RunConfig(
#         response_modalities=["TEXT"],
#         session_resumption=types.SessionResumptionConfig()
#     )

#     # Create a LiveRequestQueue for this session
#     live_request_queue = LiveRequestQueue()

#     # Start agent session
#     live_events = runner.run_live(
#         session=session,
#         live_request_queue=live_request_queue,
#         run_config=run_config,
#     )
#     return live_events, live_request_queue

# def webhook_live_events(live_events):
#     """Sends live events to a Discord webhook"""
#     async def process_events():
#         async for event in live_events:
#             print(f"Event ID: {event.id}, Author: {event.author}")
#             if event.is_final_response() and event.content and event.content.parts and event.content.parts[0].text:
#                 message = event.content.parts[0].text
#                 print(f"Sending message to webhook: {message}")
#                 webhook.send_webhook_message(os.getenv("AGENT_WEBHOOK_URL"), message)


#     asyncio.run(process_events())