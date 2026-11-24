import json
import sys

sys.stdout.reconfigure(encoding="utf-8")


def main():
    with open("result.json", encoding="utf-8") as f:
        data = json.load(f)

    task = data.get("tasks_output", [{}])[0]
    messages = task.get("messages", [])

    # Map tool_call_id -> tool result message
    results_map = {
        m["tool_call_id"]: m for m in messages if "tool_call_id" in m
    }

    tool_calls_list = []
    seq = 0
    for msg in messages:
        if "tool_calls" in msg and msg["tool_calls"]:
            seq += 1
            for tc in msg["tool_calls"]:
                tc_id = tc.get("id")
                res_msg = results_map.get(tc_id, {})
                entry = {
                    "sequence": seq,
                    "tool_name": tc.get("function", {}).get("name"),
                    "arguments": tc.get("function", {}).get("arguments"),
                    "content": res_msg.get("content", ""),
                }
                tool_calls_list.append(entry)

    print(json.dumps(tool_calls_list, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
