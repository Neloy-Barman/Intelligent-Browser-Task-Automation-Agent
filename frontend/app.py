# Run command: streamlit run frontend/app.py

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

from crew import crew

st.set_page_config(page_title="Browser Automation Agent", layout="centered")

st.title("Browser Automation Agent")
st.write("Enter a browser automation task and run it.")

task = st.text_input("Task", placeholder="e.g. Visit https://example.com and report the page title.")

if st.button("Run"):
    if not task.strip():
        st.warning("Please enter a task.")
    else:
        with st.spinner("Running agent..."):
            try:
                result = crew.kickoff(inputs={"user_task": task.strip()})
                st.success("Done")
                st.subheader("Result")
                st.write(result)
            except Exception as e:
                st.error(f"Error: {e}")
            finally:
                import shutil

                shutil.rmtree(".playwright-mcp", ignore_errors=True)


# New (streaming) version, kept for reference:
# import os
# import sys
# import threading
# import time
# sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# import streamlit as st
# from crew import crew
# st.set_page_config(page_title="Browser Automation Agent", layout="centered")
# st.title("Browser Automation Agent")
# st.write("Enter a browser automation task and run it.")
# task = st.text_input("Task", placeholder="e.g. Visit https://example.com and report the page title.")
# if st.button("Run"):
#     if not task.strip():
#         st.warning("Please enter a task.")
#     else:
#         events = []
#         lock = threading.Lock()
#         def step_cb(step):
#             with lock:
#                 events.append(("Step", str(step)))
#         def task_cb(output):
#             with lock:
#                 events.append(("Task", str(output)))
#         crew.step_callback = step_cb
#         crew.task_callback = task_cb
#         result_holder = {"result": None, "error": None}
#         def worker():
#             try:
#                 result_holder["result"] = crew.kickoff(inputs={"user_task": task.strip()})
#             except Exception as e:
#                 result_holder["error"] = e
#         thread = threading.Thread(target=worker, daemon=True)
#         thread.start()
#         status = st.status("Running agent...", expanded=True)
#         rendered = 0
#         while thread.is_alive():
#             with lock:
#                 current = list(events)
#             while rendered < len(current):
#                 title, content = current[rendered]
#                 with st.expander(f"{title} {rendered + 1}", expanded=False):
#                     st.code(content)
#                 rendered += 1
#             time.sleep(0.5)
#         with lock:
#             current = list(events)
#         while rendered < len(current):
#             title, content = current[rendered]
#             with st.expander(f"{title} {rendered + 1}", expanded=False):
#                 st.code(content)
#             rendered += 1
#         thread.join()
#         if result_holder["error"] is not None:
#             status.update(label="Failed", state="error")
#             st.error(f"Error: {result_holder['error']}")
#         else:
#             status.update(label="Done", state="complete")
#             st.success("Done")
#             st.subheader("Result")
#             st.write(result_holder["result"])
#         import shutil
#         shutil.rmtree(".playwright-mcp", ignore_errors=True)
