import sys, json, subprocess, time, socket
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import tuned

lab = tuned.lab


def command():
    cmd = tuned.command()
    cmd[cmd.index("-c") + 1] = "8192"
    return cmd


def port():
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((lab.HOST, lab.PORT))


if __name__ == "__main__":
    port()
    data = dict(args=command(), before=lab.gpu_memory())
    with open("preflight.log", "wb") as f, subprocess.Popen(
        command(), stdout=f, stderr=f, env=lab.server_environment()
    ) as child:
        try:
            tuned.trim_after_load(child)
            data["ready"] = lab.gpu_memory()
            data["ctx"] = lab.api("props")["default_generation_settings"]["n_ctx"]
            prompt = (
                "The workshop code is VIOLET. Remember it.\n"
                + "A plain test record.\n" * 1100
                + "\nWhat is the workshop code? Answer only with the code."
            )
            payload = {
                "model": lab.ALIAS,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 20,
                "temperature": 0,
                "cache_prompt": False,
                "chat_template_kwargs": {"enable_thinking": False},
            }
            reply = lab.api("v1/chat/completions", payload, timeout=360)
            data.update(
                timing=reply["timings"],
                answer=reply["choices"][0]["message"]["content"],
                after=lab.gpu_memory(),
            )
            print(data["ctx"], data["timing"], data["answer"])
            assert (
                data["ctx"] == 8192
                and data["timing"]["prompt_n"] > 4096
                and "VIOLET" in data["answer"].upper()
            )
        finally:
            Path("preflight.json").write_text(json.dumps(data, indent=2))
            if child.poll() is None:
                child.terminate()
