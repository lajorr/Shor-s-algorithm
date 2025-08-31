# from multiprocessing import Process, Queue
from concurrent.futures import ThreadPoolExecutor
import sys
from threading import Thread
from queue import Queue
from typing import Any, Dict
import streamlit as st
from capture import capture_tcp_packets
import json
import time
import streamlit.components.v1 as components

from finalShor import get_decrypted_values


def load_css(file_name):
    with open(file_name) as f:
        css = f.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


processed_q = Queue(2)
packet_queue = Queue(10)


def process_pkt(pkt: Dict[str, Any]):
    try:

        # with open("packets.txt", "wb") as f:
        #     f.write(json.dumps([to_write]).encode())
        result = get_decrypted_values(pkt.get("enc_key"), pkt.get("content"))
        # print(f'result {result}')
        processed_q.put(result)
        # return extracted

    except Exception as e:
        st.error(f"Quantum decryption failed: {e}")
        return {}


if __name__ == "__main__":

    st.set_page_config(
        page_title="Shor's Attack Demo",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    st.markdown("""<div class="page-title">SHOR'S QUANTUM ATTACK DEMO</div>""",
                unsafe_allow_html=True)

    load_css("main_page.css")

    interface = r"\Device\NPF_Loopback"
    # interface = r"\Device\NPF_{A58318F4-6CC1-4328-B113-B6E19D5EDC18}"

    if 'packet_count' not in st.session_state:
        st.session_state.packet_count = 0
    if 'terminal_lines' not in st.session_state:
        st.session_state.terminal_lines = []
    if 'termina2_lines' not in st.session_state:
        st.session_state.terminal2_lines = []
    if 'spinner_added' not in st.session_state:
        st.session_state.spinner_added = False
    if 'spinner2_added' not in st.session_state:
        st.session_state.spinner2_added = False

    button_placeholder = st.empty()

    clicked = button_placeholder.button("Start Capturing Packets")

    packet_counter_placeholder = st.empty()

    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if clicked:
            button_placeholder.button("Capturing...")

    if clicked:
        capture_process = Thread(
            target=capture_tcp_packets, args=(packet_queue, interface, 8000), daemon=True)
        capture_process.start()
        executor = ThreadPoolExecutor(max_workers=1)

        col1, col2 = st.columns([1, 1])
        with col1:
            terminal_placeholder = st.empty()

        with col2:
            terminal2_placeholder = st.empty()
            # iframe_code = """
            # <div style="
            #     width: 99vw;
            #     height: 99vh;
            #     border-radius: 20px;
            #     overflow: hidden;
            #     margin: 0;
            #     padding: 0;
            #     box-shadow: 0 0 10px rgba(0,0,0,0.2);
            # ">
            # <iframe src="http://localhost:8502"
            #     style="border:none; width:100%; height:100%;"
            #     frameborder="0"
            #     scrolling="no">
            # </iframe>
            # """
            # components.html(iframe_code, height=690)

        # index = 1

        if not st.session_state.spinner_added:
            loading_text = f"<span class='spinner-red'></span><span class='loading-text'>Capturing Packets...</span>\n\n"
            st.session_state.terminal_lines.insert(0, loading_text)
            st.session_state.spinner_added = True

        if not st.session_state.spinner2_added:
            loading_text = f"<span class='spinner-red'></span><span class='loading-text'>Running Shors</span>\n\n"
            st.session_state.terminal2_lines.insert(0, loading_text)
            st.session_state.spinner2_added = True

        terminal_output = "\n".join(st.session_state.terminal_lines)
        terminal2_output = "\n".join(st.session_state.terminal2_lines)
        terminal_placeholder.markdown(
            f'<div class="terminal"><pre>{terminal_output}</pre></div>', unsafe_allow_html=True)
        terminal2_placeholder.markdown(
            f'<div class="terminal"><pre>{terminal2_output}</pre></div>', unsafe_allow_html=True)

        time.sleep(0.5)

        try:
            while True:
                packet_counter_placeholder.markdown(f"""
                        <div class="packet-counter">Packets Captured: {st.session_state.packet_count}</div>
                        """, unsafe_allow_html=True)
                while not packet_queue.empty():

                    pkt = packet_queue.get()
                    print(f"pkt:{pkt}")
                # if pkt:
                    payload_dict = json.loads(pkt.replace("'", '"'))
                    extracted = {
                        "enc_key": payload_dict.get("enc_key"),
                        "content": payload_dict.get("content"),
                        "sender_id": payload_dict.get("sender_id"),
                        "receiver_id": payload_dict.get("receiver_id"),
                        "enc": payload_dict.get("enc")
                    }
                    # to_write = dict(extracted)
                    # to_write["index"] = index
                    # th = Thread(target=process_pkt, args=(
                    #     extracted,), daemon=True).start()
                    executor.submit(process_pkt, extracted)
                    # extracted = process_pkt(extracted)
                    # index += 1
                    # st.session_state.packet_count = index
                    formatted = "\n".join(
                        [f"<span class='prompt'>></span> {k}: {v}"for k, v in extracted.items()])

                    formatted = f"<span class='packet-header-captured blink-effect'>--- CAPTURED A PACKET ---</span>\n{formatted}\n\n"

                    st.session_state.terminal_lines.append(formatted)

                    terminal_output = "\n".join(
                        st.session_state.terminal_lines)
                    terminal_placeholder.markdown(
                        f'<div class="terminal"><pre>{terminal_output}</pre></div>',
                        unsafe_allow_html=True)
                    time.sleep(0.1)
                while not processed_q.empty():
                    pr = processed_q.get()

                    formatted2 = "\n".join(
                        [f"<span class='prompt'>></span> {k}: {v}"for k, v in pr.items()])

                    formatted2 = f"<span class='packet-header-captured blink-effect'>--- CAPTURED A PACKET ---</span>\n{formatted2}\n\n"

                    st.session_state.terminal2_lines.append(formatted2)

                    terminal2_output = "\n".join(
                        st.session_state.terminal2_lines)
                    terminal2_placeholder.markdown(
                        f'<div class="terminal"><pre>{terminal2_output}</pre></div>',
                        unsafe_allow_html=True)
                time.sleep(0.1)

        except KeyboardInterrupt:
            # capture_process
            # st.warning("Capture stopped.")
            # st.session_state.capturing = False
            sys.exit(1)
